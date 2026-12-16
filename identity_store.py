"""Durable synthetic identities for the single-process loopback portal."""
from contextlib import closing
import re
from datetime import datetime, timezone
from local_auth import Auth, PERMISSIONS


def check_identities(db):
    identities = {}
    for name, role, salt, digest, version in db.execute(
            "SELECT name,role,salt,digest,version FROM identities"):
        if (not re.fullmatch(r"[a-z0-9_-]{3,40}", name) or role not in PERMISSIONS
                or (role == "owner") != (name == "owner")
                or type(salt) is not bytes or len(salt) != 16
                or type(digest) is not bytes or len(digest) != 32
                or type(version) is not int or version < 1):
            raise ValueError("Invalid stored identity")
        identities[name] = (role, version)
    events = {}
    for name, role, version, action, actor in db.execute(
            "SELECT name,role,version,action,actor FROM identity_events ORDER BY seq"):
        if (version != events.get(name, (None, 0))[1]+1
                or (version == 1 and action not in ("create","link"))
                or (version > 1 and (action != "reset" or events[name][0] != role))
                or actor != "operator"):
            raise ValueError("Invalid identity history")
        events[name] = (role, version)
    if identities != events or (identities and "owner" not in identities):
        raise ValueError("Identity history mismatch")


class Directory(Auth):
    def __init__(self, store):
        super().__init__()
        self.store = store
        with closing(store.connect()) as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS identities (
                    name TEXT PRIMARY KEY, role TEXT NOT NULL, salt BLOB NOT NULL,
                    digest BLOB NOT NULL, version INTEGER NOT NULL);
                CREATE TABLE IF NOT EXISTS identity_events (
                    seq INTEGER PRIMARY KEY, at TEXT NOT NULL, actor TEXT NOT NULL,
                    name TEXT NOT NULL, role TEXT NOT NULL, version INTEGER NOT NULL,
                    action TEXT NOT NULL, UNIQUE(name,version));
            """)
            check_identities(db)
            self.accounts = {n:(r,s,h) for n,r,s,h in db.execute(
                "SELECT name,role,salt,digest FROM identities")}

    def add(self, username, password, role, *, link=False):
        if (role=="owner") != (username=="owner") or (not self.accounts and role!="owner"):
            raise ValueError("Bootstrap owner first. Owner role is reserved.")
        candidate = Auth()
        candidate.add(username,password,role)
        self._write(username,candidate.accounts[username],"link" if link else "create")

    def reset(self, username, password):
        if username not in self.accounts:
            raise ValueError("Unknown account")
        candidate = Auth()
        candidate.add(username,password,self.accounts[username][0])
        self._write(username,candidate.accounts[username],"reset")

    def _write(self, name, entry, action):
        role, salt, digest = entry
        with closing(self.store.connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT version,role FROM identities WHERE name=?",(name,)).fetchone()
            if action == "reset":
                if not row or row[1] != role:
                    raise ValueError("Identity changed")
                version = row[0]+1
                db.execute("UPDATE identities SET salt=?,digest=?,version=? WHERE name=?",
                           (salt,digest,version,name))
            else:
                legacy = db.execute("SELECT 1 FROM records WHERE kind='member' AND id=?",(name,)).fetchone()
                if row or bool(legacy) != (action=="link") or (legacy and role not in ("partner","customer")):
                    raise ValueError("Duplicate or unconfirmed legacy identity")
                version = 1
                db.execute("INSERT INTO identities VALUES (?,?,?,?,?)",(name,role,salt,digest,version))
            db.execute("INSERT INTO identity_events(at,actor,name,role,version,action) VALUES (?,?,?,?,?,?)",
                       (datetime.now(timezone.utc).isoformat(),"operator",name,role,version,action))
            db.commit()
        self.accounts[name] = entry
        self.sessions = {k:v for k,v in self.sessions.items() if v[0] != name}

    def history(self):
        with closing(self.store.connect()) as db:
            return db.execute("SELECT at,actor,name,role,action FROM identity_events ORDER BY seq DESC LIMIT 100").fetchall()
