"""
Copy accounts from a cricket_multiplayer.db file into Turso (run once, on your own computer)
============================================================================================
1. In the game, open Accounts, enter the admin code and click "Download the database (.db)".
2. Put your Turso details in .streamlit/secrets.toml (see turso_store.py).
3. Run:  python turso_import.py path/to/cricket_multiplayer.db

It only adds: accounts whose username is already on Turso are skipped (with their seasons), nothing on Turso is
changed or deleted, and the .db file itself is only read. Sign-ins are copied too, so nobody has to sign in again.
Safe to run more than once.
"""

import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import multiplayer
import turso_store


def main():
    if len(sys.argv) != 2 or not Path(sys.argv[1]).is_file():
        sys.exit("Usage: python turso_import.py path/to/cricket_multiplayer.db")
    remote = turso_store.connect()
    if not remote:
        sys.exit("Turso isn't set up: add TURSO_DATABASE_URL and TURSO_AUTH_TOKEN to .streamlit/secrets.toml first.")
    remote.executescript(multiplayer.ACCOUNT_SCHEMA)

    src = sqlite3.connect(f"file:{Path(sys.argv[1]).resolve().as_posix()}?mode=ro", uri=True)  # read-only
    src.row_factory = sqlite3.Row
    with closing(src):
        have = {r[0].lower() for r in remote.execute("select username from users").fetchall()}
        added = skipped = sessions = seasons = 0
        for u in src.execute("select * from users order by id"):
            if u["username"].lower() in have:
                skipped += 1
                continue
            new_id = remote.execute(
                "insert into users (username, pw_hash, salt, team, wins, losses, created) values (?, ?, ?, ?, ?, ?, ?)",
                (u["username"], bytes(u["pw_hash"]), bytes(u["salt"]), u["team"], u["wins"], u["losses"], u["created"])).lastrowid
            added += 1
            rows = [(s["token"], new_id, s["created"]) for s in src.execute("select * from sessions where user_id = ?", (u["id"],))]
            remote.executemany("insert or ignore into sessions (token, user_id, created) values (?, ?, ?)", rows)
            sessions += len(rows)
            sn = src.execute("select * from seasons where user_id = ?", (u["id"],)).fetchone()
            if sn:
                remote.execute("insert or ignore into seasons (user_id, data, updated) values (?, ?, ?)", (new_id, sn["data"], sn["updated"]))
                seasons += 1
    print(f"Copied {added} accounts ({sessions} sign-ins, {seasons} IPL seasons) to Turso. "
          f"Skipped {skipped} already there.")


if __name__ == "__main__":
    main()
