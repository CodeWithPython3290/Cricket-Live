"""
Online multiplayer for Cricket League 3D, stored in a SQLite .db file
=====================================================================
Everything multiplayer lives in cricket_multiplayer.db:

* users / sessions - accounts (username + salted PBKDF2 password hash) and sign-in tokens
* rooms / room_players - match rooms with 5-letter codes, and who is in each one
* events - the messages the two players' games send each other (every delivery and result)
* seasons - each signed-in player's IPL season in progress (fixtures, results, playoffs), saved after every match

The game sends requests through a small bridge component on the Cricket Live Hub page
(templates/index.html), and streamlit_app.py passes each one to handle(). It all runs inside
the Streamlit app, so anyone who can open the app, anywhere, can create or join a room.

Permanent accounts: when Turso is set up (see turso_store.py), users, sessions and seasons are kept on Turso
so they survive restarts, while rooms  and match messages stay in the local file (they're only needed during a
match, and online play needs them fast).
"""

import base64
import hashlib
import hmac
import json
import re
import secrets
import sqlite3
import threading
import time
from contextlib import closing
from pathlib import Path

import turso_store

DB_PATH = Path(__file__).resolve().parent / "cricket_multiplayer.db"
TEAMS = {"CSK", "MI", "RCB", "KKR", "DC", "PBKS", "RR", "SRH", "GT", "LSG"}
USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,16}$")
CODE_CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
STALE_AFTER = 25          # seconds without polling before a player counts as disconnected
MAX_PAYLOAD = 20_000      # bytes per game message

ACCOUNT_SCHEMA = """
create table if not exists users (
    id       integer primary key autoincrement,
    username text not null unique collate nocase,
    pw_hash  blob not null,
    salt     blob not null,
    team     text not null default 'MI',
    wins     integer not null default 0,
    losses   integer not null default 0,
    created  real not null
);
create table if not exists sessions (
    token   text primary key,
    user_id integer not null references users(id) on delete cascade,
    created real not null
);
create table if not exists seasons (
    user_id integer primary key references users(id) on delete cascade,
    data    text not null,
    updated real not null
);
create table if not exists achievements (
    user_id integer primary key references users(id) on delete cascade,
    data    text not null,
    updated real not null
);
"""
LIVE_SCHEMA = """
create table if not exists rooms (
    code    text primary key,
    host_id integer not null,
    overs   integer not null,
    wkts    integer not null,
    closed  integer not null default 0,
    created real not null,
    updated real not null
);
create table if not exists room_players (
    code      text not null references rooms(code) on delete cascade,
    user_id   integer not null,
    name      text not null,
    team      text not null,
    last_seen real not null,
    wins      integer not null default 0,
    primary key (code, user_id)
);
create table if not exists events (
    id      integer primary key autoincrement,
    code    text not null,
    sender  integer not null,
    payload text not null,
    req_id  text unique,
    created real not null
);
create index if not exists events_by_room on events (code, id);
"""
SCHEMA = ACCOUNT_SCHEMA + LIVE_SCHEMA
LIVE_TABLES = re.compile(r"\b(rooms|room_players|events)\b", re.IGNORECASE)


class ApiError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status, self.message = status, message


def connect():
    conn = sqlite3.connect(DB_PATH, timeout=15, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("pragma foreign_keys = on")
    return conn


class SplitConnection:
    """Sends each statement to the right database: rooms and match messages to the local file, everything about
    accounts (users, sessions, seasons) to Turso. No statement touches both."""

    def __init__(self, local, accounts):
        self.local, self.accounts = local, accounts

    def execute(self, sql, params=()):
        local = LIVE_TABLES.search(sql) or sql.lstrip()[:8].lower().startswith(("pragma", "begin", "commit", "rollback"))
        return (self.local if local else self.accounts).execute(sql, params)


_ready = False
_remote = None  # the TursoConnection, once init_db() has found Turso set up


def init_db():
    global _ready, _remote
    if _ready:
        return
    with closing(connect()) as conn:
        conn.execute("pragma journal_mode = wal")  # lets many players read while one writes
        conn.executescript(SCHEMA)
        # older files: add the column that shows each player's rank in a room (adds a column, deletes nothing)
        if "wins" not in [r[1] for r in conn.execute("pragma table_info(room_players)")]:
            conn.execute("alter table room_players add column wins integer not null default 0")
    _remote = turso_store.connect()
    if _remote:
        _remote.executescript(ACCOUNT_SCHEMA)
    _ready = True


def using_turso():
    init_db()
    return _remote is not None


# --------------------------------------------------------------------------- #
# Accounts
# --------------------------------------------------------------------------- #
def _hash(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200_000)


def _profile(row):
    return {"id": row["id"], "username": row["username"], "team": row["team"],
            "wins": row["wins"], "losses": row["losses"]}


def _user_row(conn, user_id):
    return conn.execute("select * from users where id = ?", (user_id,)).fetchone()


AUTH_CACHE_SECONDS = 30
_auth_cache = {}  # token -> (user row, expiry); only with Turso, where every lookup is a trip over the internet


def _forget(token):
    _auth_cache.pop(token, None)


# Who's online: the last time each signed-in player's game was heard from, and what they were doing. Kept in memory
# only (nothing is written to the database), so it starts empty whenever the app restarts.
ONLINE_WITHIN = 120  # seconds: heard from in the last 2 minutes = online (the game checks in every 45 s)
ACTIVITIES = {"menu": "In the menus", "cpu": "Playing vs CPU", "season": "Playing an IPL season match",
              "scenario": "Playing a match scenario", "tutorial": "Doing the tutorial", "online": "Playing online", "lobby": "In the online lobby"}
_presence = {}  # user id -> (last seen, activity key)


def _seen(user_id, activity=None):
    prev = _presence.get(user_id)
    _presence[user_id] = (time.time(), activity if activity in ACTIVITIES else (prev[1] if prev else ""))


def _auth(conn, data):
    token = data.get("token")
    hit = _auth_cache.get(token) if token else None
    if hit and hit[1] > time.time():
        _seen(hit[0]["id"], data.get("activity"))
        return hit[0]
    row = conn.execute("select u.* from sessions s join users u on u.id = s.user_id where s.token = ?",
                       (token,)).fetchone() if token else None
    if not row:
        raise ApiError(401, "Please sign in again.")
    if _remote is not None:
        if len(_auth_cache) > 5000:
            _auth_cache.clear()
        _auth_cache[token] = (row, time.time() + AUTH_CACHE_SECONDS)
    _seen(row["id"], data.get("activity"))
    return row


def _new_session(conn, user_id):
    token = secrets.token_urlsafe(32)
    conn.execute("insert into sessions (token, user_id, created) values (?, ?, ?)", (token, user_id, time.time()))
    return {"token": token, "profile": _profile(_user_row(conn, user_id))}


def op_signup(conn, d, rid):
    username, password = str(d.get("username") or "").strip(), str(d.get("password") or "")
    if not USERNAME_RE.match(username):
        raise ApiError(400, "Usernames are 3-16 letters, numbers or _.")
    if len(password) < 6:
        raise ApiError(400, "Passwords need at least 6 characters.")
    if conn.execute("select 1 from users where username = ?", (username,)).fetchone():
        raise ApiError(409, "That username is taken. Try another one.")
    salt = secrets.token_bytes(16)
    cur = conn.execute("insert into users (username, pw_hash, salt, created) values (?, ?, ?, ?)",
                       (username, _hash(password, salt), salt, time.time()))
    return _new_session(conn, cur.lastrowid)


def op_login(conn, d, rid):
    row = conn.execute("select * from users where username = ?", (str(d.get("username") or "").strip(),)).fetchone()
    if not row or not hmac.compare_digest(turso_store.as_bytes(row["pw_hash"]),
                                         _hash(str(d.get("password") or ""), turso_store.as_bytes(row["salt"]))):
        raise ApiError(401, "Wrong username or password.")
    return _new_session(conn, row["id"])


def op_me(conn, d, rid):
    return {"profile": _profile(_auth(conn, d))}


def op_ping(conn, d, rid):
    """The game checks in every 45 s while a player is signed in, so the admin view can show who's online."""
    _auth(conn, d)
    return {"ok": True}


def op_logout(conn, d, rid):
    try:
        _presence.pop(_auth(conn, d)["id"], None)  # signed out: no longer shown as online
    except ApiError:
        pass
    _forget(d.get("token"))
    conn.execute("delete from sessions where token = ?", (d.get("token"),))
    return {"ok": True}


def op_team(conn, d, rid):
    user, team = _auth(conn, d), d.get("team")
    if team not in TEAMS:
        raise ApiError(400, "Unknown team.")
    conn.execute("update users set team = ? where id = ?", (team, user["id"]))
    _forget(d.get("token"))
    return {"ok": True}


def op_result(conn, d, rid):
    user = _auth(conn, d)
    column = "wins" if d.get("won") else "losses"
    conn.execute(f"update users set {column} = {column} + 1 where id = ?", (user["id"],))
    _forget(d.get("token"))
    profile = _profile(_user_row(conn, user["id"]))
    conn.execute("update room_players set wins = ? where user_id = ?", (profile["wins"], user["id"]))  # rank shown in the room
    return {"profile": profile}


# --------------------------------------------------------------------------- #
# Rooms
# --------------------------------------------------------------------------- #
def _code(value):
    return str(value or "").upper().strip()


def _snapshot(conn, code):
    room = conn.execute("select * from rooms where code = ?", (code,)).fetchone()
    players = conn.execute("select user_id, name, team, wins from room_players where code = ? order by rowid", (code,)).fetchall()
    return {"t": "room", "code": code, "overs": room["overs"], "wkts": room["wkts"],
            "players": [{"id": p["user_id"], "name": p["name"], "team": p["team"], "wins": p["wins"], "host": p["user_id"] == room["host_id"]}
                        for p in players]}


def _event(conn, code, sender, payload, req_id=None):
    now = time.time()
    conn.execute("insert or ignore into events (code, sender, payload, req_id, created) values (?, ?, ?, ?, ?)",
                 (code, sender, json.dumps(payload), req_id, now))
    conn.execute("update rooms set updated = ? where code = ?", (now, code))


def _joined(conn, code):
    since = conn.execute("select coalesce(max(id), 0) from events where code = ?", (code,)).fetchone()[0]
    return {"code": code, "room": _snapshot(conn, code), "since": since}


def _open_room(conn, code):
    room = conn.execute("select * from rooms where code = ? and closed = 0", (_code(code),)).fetchone()
    if not room:
        raise ApiError(404, "No room found with that code.")
    return room


def _in_room(conn, code, user_id):
    return conn.execute("select 1 from room_players where code = ? and user_id = ?", (code, user_id)).fetchone() is not None


def _add_player(conn, code, user):
    conn.execute("insert into room_players (code, user_id, name, team, last_seen, wins) values (?, ?, ?, ?, ?, ?)",
                 (code, user["id"], user["username"], user["team"], time.time(), user["wins"]))
    _event(conn, code, 0, _snapshot(conn, code))


def _remove_player(conn, room, user_id):
    code = room["code"]
    conn.execute("delete from room_players where code = ? and user_id = ?", (code, user_id))
    _event(conn, code, user_id, {"t": "leave"})
    _event(conn, code, 0, _snapshot(conn, code))
    left = conn.execute("select count(*) from room_players where code = ?", (code,)).fetchone()[0]
    if user_id == room["host_id"] or not left:
        conn.execute("update rooms set closed = 1 where code = ?", (code,))


def _cleanup(conn):
    """Forget rooms nobody has used for an hour, and old messages."""
    now = time.time()
    conn.execute("delete from rooms where updated < ?", (now - 3600,))
    conn.execute("delete from events where created < ?", (now - 2 * 3600,))


def op_room_create(conn, d, rid):
    user = _auth(conn, d)
    _cleanup(conn)
    code = "".join(secrets.choice(CODE_CHARS) for _ in range(5))
    while conn.execute("select 1 from rooms where code = ?", (code,)).fetchone():
        code = "".join(secrets.choice(CODE_CHARS) for _ in range(5))
    overs = max(1, min(50, int(d.get("overs") or 2)))
    wkts = max(1, min(10, int(d.get("wkts") or 3)))
    now = time.time()
    conn.execute("insert into rooms (code, host_id, overs, wkts, created, updated) values (?, ?, ?, ?, ?, ?)",
                 (code, user["id"], overs, wkts, now, now))
    _add_player(conn, code, user)
    return _joined(conn, code)


def op_room_join(conn, d, rid):
    user, room = _auth(conn, d), _open_room(conn, d.get("code"))
    if not _in_room(conn, room["code"], user["id"]):
        if conn.execute("select count(*) from room_players where code = ?", (room["code"],)).fetchone()[0] >= 2:
            raise ApiError(409, "That room is already full.")
        _add_player(conn, room["code"], user)
    return _joined(conn, room["code"])


def op_room_leave(conn, d, rid):
    user = _auth(conn, d)
    room = conn.execute("select * from rooms where code = ?", (_code(d.get("code")),)).fetchone()
    if room and _in_room(conn, room["code"], user["id"]):
        _remove_player(conn, room, user["id"])
    return {"ok": True}


def op_room_team(conn, d, rid):
    user, room, team = _auth(conn, d), _open_room(conn, d.get("code")), d.get("team")
    if team not in TEAMS:
        raise ApiError(400, "Unknown team.")
    if not _in_room(conn, room["code"], user["id"]):
        raise ApiError(403, "You're not in this room.")
    conn.execute("update room_players set team = ? where code = ? and user_id = ?", (team, room["code"], user["id"]))
    conn.execute("update users set team = ? where id = ?", (team, user["id"]))
    _forget(d.get("token"))
    _event(conn, room["code"], 0, _snapshot(conn, room["code"]))
    return {"ok": True}


def op_send(conn, d, rid):
    user, room = _auth(conn, d), _open_room(conn, d.get("code"))
    if not _in_room(conn, room["code"], user["id"]):
        raise ApiError(403, "You're not in this room.")
    if len(json.dumps(d.get("payload"))) > MAX_PAYLOAD:
        raise ApiError(413, "Message too large.")
    _event(conn, room["code"], user["id"], d.get("payload"), rid)
    return {"ok": True}


def op_poll(conn, d, rid):
    user, code = _auth(conn, d), _code(d.get("code"))
    room = conn.execute("select * from rooms where code = ?", (code,)).fetchone()
    if not room:
        raise ApiError(404, "This room has closed.")
    now = time.time()
    conn.execute("update room_players set last_seen = ? where code = ? and user_id = ?", (now, code, user["id"]))
    if not room["closed"]:  # drop players whose game stopped checking in
        for p in conn.execute("select user_id from room_players where code = ? and last_seen < ?",
                              (code, now - STALE_AFTER)).fetchall():
            _remove_player(conn, room, p["user_id"])
            room = conn.execute("select * from rooms where code = ?", (code,)).fetchone()
    if not _in_room(conn, code, user["id"]):  # this player's game stopped checking in and was dropped (or never joined)
        raise ApiError(410, "You lost connection and were removed from the match.")
    rows =conn.execute("select id, sender, payload from events where code = ? and id > ? and sender != ? order by id limit 200",
                        (code, int(d.get("since") or 0), user["id"])).fetchall()
    events = [{"id": r["id"], "from": r["sender"], "payload": json.loads(r["payload"])} for r in rows]
    if not events and (room["closed"] or not _in_room(conn, code, user["id"])):
        raise ApiError(404, "This room has closed.")
    return {"events": events}


# --------------------------------------------------------------------------- #
# IPL season mode (signed-in players only): one saved season per account
# --------------------------------------------------------------------------- #
MAX_SEASON = 200_000  # bytes; a full 74-match season is about 15 KB


def op_season_load(conn, d, rid):
    user = _auth(conn, d)
    row = conn.execute("select data from seasons where user_id = ?", (user["id"],)).fetchone()
    return {"season": json.loads(row["data"]) if row else None}


def op_season_save(conn, d, rid):
    user, season = _auth(conn, d), d.get("season")
    if not isinstance(season, dict) or season.get("team") not in TEAMS or not isinstance(season.get("fixtures"), list):
        raise ApiError(400, "That season data isn't valid.")
    data = json.dumps(season)
    if len(data) > MAX_SEASON:
        raise ApiError(413, "Season data too large.")
    conn.execute("insert into seasons (user_id, data, updated) values (?, ?, ?) "
                 "on conflict(user_id) do update set data = excluded.data, updated = excluded.updated",
                 (user["id"], data, time.time()))
    return {"ok": True}


def op_season_reset(conn, d, rid):
    user = _auth(conn, d)
    conn.execute("delete from seasons where user_id = ?", (user["id"],))
    return {"ok": True}


# --------------------------------------------------------------------------- #
# Achievements: {id: unlocked-at (ms)} per account. The game sends what it has; the two are merged (an achievement is
# never taken away) and the merged set comes back.
# --------------------------------------------------------------------------- #
ACH_ID_RE = re.compile(r"^[A-Za-z0-9]{1,24}$")
COUNTER_RE = re.compile(r"^c[A-Z]")  # e.g. cFours: a count, not an unlock time


def op_ach_sync(conn, d, rid):
    user = _auth(conn, d)
    incoming = d.get("ach") or {}
    if not isinstance(incoming, dict):
        raise ApiError(400, "That achievement data isn't valid.")
    row = conn.execute("select data from achievements where user_id = ?", (user["id"],)).fetchone()
    try:
        have = json.loads(row["data"]) if row else {}
    except ValueError:
        have = {}
    changed = False
    for k, v in incoming.items():
        if not (isinstance(k, str) and ACH_ID_RE.match(k) and isinstance(v, (int, float)) and not isinstance(v, bool)):
            continue
        if COUNTER_RE.match(k):  # a running total (fours, sixes, runs, wickets, wins): keep the higher of the two
            if int(v) > int(have.get(k) or 0):
                have[k] = int(v)
                changed = True
        elif k not in have:
            have[k] = int(v)
            changed = True
    if len(have) > 1000:  # (557 achievements and about 60 counters)
        raise ApiError(413, "Too many achievements.")
    if changed:
        conn.execute("insert into achievements (user_id, data, updated) values (?, ?, ?) "
                     "on conflict(user_id) do update set data = excluded.data, updated = excluded.updated",
                     (user["id"], json.dumps(have), time.time()))
    return {"ach": have}


# --------------------------------------------------------------------------- #
# Admin view (the game's "Accounts" button, behind an admin code): read-only, and never includes password hashes,
# salts or sign-in tokens. Only a SHA-256 fingerprint of the code is kept here, so the code can't be read from the
# public repo; after 5 wrong codes, all admin requests are refused for 60 seconds.
# --------------------------------------------------------------------------- #
ADMIN_CODE_SHA256 = "de9d623d1930d4fb0887ff62add5fd384eb87eba1996399eb5b080f64f90ac6a"
ADMIN_MAX_TRIES, ADMIN_LOCKOUT_SECONDS, MAX_DB_DOWNLOAD = 5, 60, 8_000_000
_admin_guard = {"tries": 0, "until": 0.0}
_admin_lock = threading.Lock()


def _admin_check(d):
    code = str(d.get("code") or "").strip()
    with _admin_lock:
        wait = _admin_guard["until"] - time.time()
        if wait > 0:
            raise ApiError(429, f"Too many wrong codes. Try again in {int(wait) + 1} seconds.")
        if hmac.compare_digest(hashlib.sha256(code.encode()).hexdigest(), ADMIN_CODE_SHA256):
            _admin_guard["tries"] = 0
            return
        _admin_guard["tries"] += 1
        if _admin_guard["tries"] >= ADMIN_MAX_TRIES:
            _admin_guard.update(tries=0, until=time.time() + ADMIN_LOCKOUT_SECONDS)
    raise ApiError(403, "That code isn't right.")


def op_admin(conn, d, rid):
    _admin_check(d)
    return admin_overview(conn)


def _accounts_file():
    """With Turso: a fresh .db file holding the accounts, sign-ins and seasons copied from Turso (hashes and salts
    turned back into the binary values the local file uses), so it's the same kind of backup as without Turso."""
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "backup.db"
        with closing(sqlite3.connect(path, isolation_level=None)) as out:
            out.executescript(SCHEMA)
            out.execute("begin")
            for r in _remote.execute("select id, username, pw_hash, salt, team, wins, losses, created from users").fetchall():
                out.execute("insert into users values (?, ?, ?, ?, ?, ?, ?, ?)", (r[0], r[1], turso_store.as_bytes(r[2]),
                            turso_store.as_bytes(r[3]), r[4], r[5], r[6], r[7]))
            out.executemany("insert into sessions values (?, ?, ?)",
                            [tuple(r) for r in _remote.execute("select token, user_id, created from sessions").fetchall()])
            out.executemany("insert into seasons values (?, ?, ?)",
                            [tuple(r) for r in _remote.execute("select user_id, data, updated from seasons").fetchall()])
            out.executemany("insert into achievements values (?, ?, ?)",
                            [tuple(r) for r in _remote.execute("select user_id, data, updated from achievements").fetchall()])
            out.execute("commit")
        return path.read_bytes()


def op_admin_db(conn, d, rid):
    _admin_check(d)
    if _remote is not None:
        data = _accounts_file()
    else:
        data = conn.serialize() if hasattr(conn, "serialize") else None  # Python 3.11+: a consistent copy, WAL included
        if data is None:
            conn.execute("commit")
            conn.execute("pragma wal_checkpoint(full)")
            conn.execute("begin")
            data = DB_PATH.read_bytes()
    if len(data) > MAX_DB_DOWNLOAD:
        raise ApiError(413, "The database is too big to download here.")
    return {"name": "cricket_multiplayer.db", "b64": base64.b64encode(data).decode()}


def admin_overview(conn):
    """Every account (name, team, record, sign-ins) and every saved IPL season, plus a few totals."""
    users = [dict(r) for r in conn.execute(
        "select id, username, team, wins, losses, created, "
        "(select count(*) from sessions s where s.user_id = users.id) as sign_ins from users order by created desc")]
    now = time.time()
    in_match = {r[0] for r in conn.execute("select user_id from room_players where last_seen > ?", (now - ONLINE_WITHIN,)).fetchall()}
    for u in users:  # online status (from memory, see _presence)
        seen, act = _presence.get(u["id"], (None, ""))
        u["online"] = bool(seen and now - seen <= ONLINE_WITHIN) or u["id"] in in_match
        u["activity"] = ("Playing online" if u["id"] in in_match else ACTIVITIES.get(act, "Online")) if u["online"] else ""
        u["last_seen"] = seen
    users.sort(key=lambda u: (not u["online"], -(u["last_seen"] or 0), -u["created"]))
    names = {u["id"]: u["username"] for u in users}
    seasons = []
    for row in conn.execute("select user_id, data, updated from seasons order by updated desc"):
        try:
            sn = json.loads(row["data"])
        except ValueError:
            continue
        team, fixtures = sn.get("team"), sn.get("fixtures") or []
        mine = [f for f in fixtures if f.get("res") and team in (f.get("home"), f.get("away"))]
        won = sum(1 for f in mine if (f.get("res") or {}).get("winner") == team)
        seasons.append({"player": names.get(row["user_id"], f"#{row['user_id']}"), "team": team, "year": sn.get("year"),
                        "played": len(mine), "won": won, "lost": len(mine) - won,
                        "matches_done": f"{sum(1 for f in fixtures if f.get('res'))}/74",
                        "champion": sn.get("champion") or "", "updated": row["updated"]})
    totals = {
        "storage": "Turso (permanent)" if _remote is not None else "Local file (wiped on Streamlit Cloud restarts)",
        "accounts": len(users),
        "online": sum(1 for u in users if u["online"]),
        "seasons": len(seasons),
        "rooms": conn.execute("select count(*) from rooms").fetchone()[0],
        "open_rooms": conn.execute("select count(*) from rooms where closed = 0").fetchone()[0],
        "match_messages": conn.execute("select count(*) from events").fetchone()[0],
    }
    return {"users": users, "seasons": seasons, "totals": totals}


OPS = {
    "signup": op_signup, "login": op_login, "me": op_me, "logout": op_logout, "ping": op_ping, "team": op_team, "result": op_result,
    "room_create": op_room_create, "room_join": op_room_join, "room_leave": op_room_leave,
    "room_team": op_room_team, "send": op_send, "poll": op_poll,
    "season_load": op_season_load, "ach_sync": op_ach_sync, "season_save": op_season_save, "season_reset": op_season_reset,
    "admin": op_admin, "admin_db": op_admin_db,
}


def handle(op, data, req_id=None):
    """Run one request from the game and return a JSON-friendly reply (errors come back as {"error": ...})."""
    try:
        init_db()
        fn = OPS.get(op)
        if not fn:
            raise ApiError(400, "Unknown request.")
        with closing(connect()) as conn:
            db = SplitConnection(conn, _remote) if _remote is not None else conn
            conn.execute("begin immediate")  # one short write transaction per request (on the local file)
            try:
                result = fn(db, data if isinstance(data, dict) else {}, req_id)
                conn.execute("commit")
                return result
            except BaseException:
                conn.execute("rollback")
                raise
    except ApiError as e:
        return {"error": e.message, "status": e.status}
    except turso_store.TursoError:
        return {"error": "Couldn't reach the accounts database. Try again in a moment.", "status": 503}
    except Exception:
        return {"error": "Something went wrong with online play. Try again.", "status": 500}
