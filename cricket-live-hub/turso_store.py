"""
Permanent storage for accounts on Turso (a hosted SQLite-compatible database)
=============================================================================
Streamlit Community Cloud wipes the app's files whenever it restarts, so the accounts, sign-ins and IPL seasons
can be kept on Turso instead. Set two secrets (in the app's Settings -> Secrets on Streamlit Cloud, or in
.streamlit/secrets.toml on your own computer):

    TURSO_DATABASE_URL = "libsql://your-database-your-name.turso.io"
    TURSO_AUTH_TOKEN = "..."

Without them everything stays in the local cricket_multiplayer.db file, as before.

This is a small client for Turso's HTTP API (POST /v2/pipeline), shaped like the bits of Python's sqlite3 that
multiplayer.py uses: execute() returning a cursor with fetchone() / fetchall() / lastrowid, and rows that work like
sqlite3.Row (row["name"], row[0], dict(row)). Each statement runs on its own (autocommit).
Binary values (password hashes and salts) are stored as hex text, and read back with as_bytes().
"""

import os
import threading
from pathlib import Path

import requests

SECRETS_FILE = Path(__file__).resolve().parent / ".streamlit" / "secrets.toml"
TIMEOUT = 15


class TursoError(Exception):
    """Turso couldn't be reached, or refused a statement."""


def settings():
    """(url, token) for Turso, or (None, None) when it isn't set up. Looks at environment variables (Streamlit Cloud
    also puts secrets there), then .streamlit/secrets.toml, then st.secrets."""
    url, token = os.environ.get("TURSO_DATABASE_URL"), os.environ.get("TURSO_AUTH_TOKEN")
    if not url and SECRETS_FILE.exists():
        try:
            import tomllib
            with SECRETS_FILE.open("rb") as f:
                s = tomllib.load(f)
            url, token = s.get("TURSO_DATABASE_URL"), s.get("TURSO_AUTH_TOKEN")
        except Exception:
            pass
    if not url:
        try:
            import streamlit as st
            url, token = st.secrets.get("TURSO_DATABASE_URL"), st.secrets.get("TURSO_AUTH_TOKEN")
        except Exception:
            pass
    url = str(url or "").strip()
    return (url, str(token or "").strip()) if url else (None, None)


def http_url(url):
    for scheme in ("libsql://", "turso://", "wss://", "ws://"):
        if url.startswith(scheme):
            url = "https://" + url[len(scheme):]
    return url.rstrip("/")


def as_bytes(value):
    """A stored hash or salt as bytes (Turso keeps them as hex text, the local file as real blobs)."""
    return bytes.fromhex(value) if isinstance(value, str) else value


def _arg(v):
    if v is None:
        return {"type": "null"}
    if isinstance(v, bool):
        return {"type": "integer", "value": str(int(v))}
    if isinstance(v, int):
        return {"type": "integer", "value": str(v)}
    if isinstance(v, float):
        return {"type": "float", "value": v}
    if isinstance(v, (bytes, bytearray, memoryview)):
        return {"type": "text", "value": bytes(v).hex()}
    return {"type": "text", "value": str(v)}


def _value(v):
    t = v.get("type")
    if t == "null":
        return None
    if t == "integer":
        return int(v["value"])
    if t == "float":
        return float(v["value"])
    if t == "blob":
        import base64
        b = v.get("base64") or ""
        return base64.b64decode(b + "=" * (-len(b) % 4))
    return v.get("value")


class Row:
    """Like sqlite3.Row: row["column"], row[0], dict(row)."""
    __slots__ = ("_names", "_values")

    def __init__(self, names, values):
        self._names, self._values = names, values

    def keys(self):
        return list(self._names)

    def __getitem__(self, key):
        if isinstance(key, (int, slice)):
            return self._values[key]
        try:
            return self._values[self._names.index(key)]
        except ValueError:
            raise IndexError(f"No column named {key}") from None

    def __iter__(self):
        return iter(self._values)

    def __len__(self):
        return len(self._values)


class Cursor:
    def __init__(self, result):
        names = [c.get("name") for c in result.get("cols") or []]
        self._rows = [Row(names, [_value(v) for v in row]) for row in result.get("rows") or []]
        rid = result.get("last_insert_rowid")
        self.lastrowid = int(rid) if rid is not None else None
        self.rowcount = int(result.get("affected_row_count") or 0)

    def fetchone(self):
        return self._rows.pop(0) if self._rows else None

    def fetchall(self):
        rows, self._rows = self._rows, []
        return rows

    def __iter__(self):
        return iter(self.fetchall())


_session = threading.local()  # one keep-alive HTTP connection per thread


class TursoConnection:
    def __init__(self, url, token):
        self.endpoint = http_url(url) + "/v2/pipeline"
        self.headers = {"Authorization": f"Bearer {token}"} if token else {}

    def _pipeline(self, stmts):
        s = getattr(_session, "s", None)
        if s is None:
            s = _session.s = requests.Session()
        body = {"requests": [{"type": "execute", "stmt": {"sql": sql, "args": [_arg(a) for a in params]}}
                             for sql, params in stmts] + [{"type": "close"}]}
        try:
            r = s.post(self.endpoint, json=body, headers=self.headers, timeout=TIMEOUT)
        except requests.RequestException as e:
            raise TursoError(f"Couldn't reach Turso: {type(e).__name__}") from None
        if r.status_code != 200:
            try:
                msg = r.json().get("message")
            except ValueError:
                msg = None
            raise TursoError(f"Turso answered HTTP {r.status_code}" + (f": {msg}" if msg else ""))
        out = []
        for res in r.json().get("results", [])[:len(stmts)]:
            if res.get("type") != "ok":
                raise TursoError("Turso refused a statement: " + str((res.get("error") or {}).get("message")))
            out.append(Cursor(res["response"].get("result") or {}))
        return out

    def execute(self, sql, params=()):
        return self._pipeline([(sql, tuple(params))])[0]

    def executemany(self, sql, seq):
        rows = [(sql, tuple(p)) for p in seq]
        for i in range(0, len(rows), 200):
            self._pipeline(rows[i:i + 200])

    def executescript(self, script):
        stmts = [(s.strip(), ()) for s in script.split(";") if s.strip()]
        if stmts:
            self._pipeline(stmts)

    def close(self):
        pass


def connect():
    """A TursoConnection when Turso is set up, else None."""
    url, token = settings()
    return TursoConnection(url, token) if url else None
