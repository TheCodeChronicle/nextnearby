"""Durable synthetic identities for the single-process loopback portal."""
from contextlib import closing
import re
import hashlib
import secrets
from datetime import datetime, timezone
from local_auth import Auth, PERMISSIONS
from privileged_mfa import Factors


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
                or (version > 1 and (action not in ("reset","change","recover") or events[name][0] != role))
                or (action in ("change","recover") and role not in ("customer","partner"))
                or actor != (name if action in ("change","recover") else "operator")):
            raise ValueError("Invalid identity history")
        events[name] = (role, version)
    if identities != events or (identities and "owner" not in identities):
        raise ValueError("Identity history mismatch")


class Directory(Auth):
    def __init__(self, store):
        super().__init__()
        self.store = store
        self.factors = Factors(store)
        self.recovery = {}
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

    def _factor_ok(self, username, role, code):
        return role not in ("owner","admin") or self.factors.consume(username,code)

    def enroll(self, username, confirm):
        if username not in self.accounts or self.accounts[username][0] not in ("owner","admin"):
            raise ValueError("Expected a privileged identity")
        self.factors.enroll(username,confirm)
        self.sessions = {k:v for k,v in self.sessions.items() if v[0] != username}

    def _reauth(self, name, current):
        if self.accounts[name][0] not in ("customer","partner"):
            raise ValueError("Operator reset required")
        token = self.login(name,current)
        if not token:
            raise ValueError("Reauthentication failed")
        self.logout(token)

    def issue_code(self, name, current):
        self._reauth(name,current)
        code = secrets.token_urlsafe(32)
        self.recovery[name] = (hashlib.sha256(code.encode()).digest(),self.clock()+900,5)
        return code

    def recover(self, name, code, password):
        entry = self.recovery.get(name)
        if not entry:
            return False
        digest, expiry, tries = entry
        if self.clock() >= expiry:
            self.recovery.pop(name)
            return False
        if not secrets.compare_digest(hashlib.sha256(code.encode()).digest(),digest):
            if tries==1:
                self.recovery.pop(name)
            else:
                self.recovery[name]=(digest,expiry,tries-1)
            return False
        self._replace_password(name,password,"recover")
        return True

    def change(self, name, current, password):
        self._reauth(name,current)
        if current == password:
            raise ValueError("Choose a different password")
        self._replace_password(name,password,"change")

    def _replace_password(self, name, password, action):
        candidate=Auth()
        candidate.add(name,password,self.accounts[name][0])
        self._write(name,candidate.accounts[name],action)

    def _write(self, name, entry, action):
        role, salt, digest = entry
        with closing(self.store.connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT version,role FROM identities WHERE name=?",(name,)).fetchone()
            if action in ("reset","change","recover"):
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
                       (datetime.now(timezone.utc).isoformat(),name if action in ("change","recover") else "operator",name,role,version,action))
            db.commit()
        self.recovery.pop(name,None)
        self.accounts[name] = entry
        self.sessions = {k:v for k,v in self.sessions.items() if v[0] != name}

    def history(self):
        with closing(self.store.connect()) as db:
            return db.execute("SELECT at,actor,name,role,action FROM identity_events ORDER BY seq DESC LIMIT 100").fetchall()
