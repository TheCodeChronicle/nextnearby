"""Loopback-only operator provisioning and replay-resistant TOTP verification."""
import base64
from contextlib import closing
import hmac
import os
import re
import secrets
import sqlite3
import stat
import time


def code_at(secret, step):
    digest = hmac.digest(secret, step.to_bytes(8, "big"), "sha1")
    offset = digest[-1] & 15
    number = int.from_bytes(digest[offset:offset+4], "big") & 0x7fffffff
    return f"{number % 1000000:06d}"


class Factors:
    def __init__(self, store, clock=time.time):
        self.clock = clock
        self.path = store.path.with_name(store.path.name + ".factors")
        try:
            os.close(os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
        except FileExistsError:
            pass
        info = self.path.lstat()
        if (not stat.S_ISREG(info.st_mode) or info.st_mode & 0o077 or info.st_nlink != 1
                or info.st_uid != os.getuid()):
            raise ValueError("Expected an operator-only factor file")
        with closing(self.connect()) as db:
            db.execute("CREATE TABLE IF NOT EXISTS factors (name TEXT PRIMARY KEY, secret BLOB NOT NULL, last_step INTEGER NOT NULL)")

    def connect(self):
        return sqlite3.connect(self.path.as_uri()+"?mode=rw", uri=True)

    def enrolled(self, name):
        with closing(self.connect()) as db:
            return bool(db.execute("SELECT 1 FROM factors WHERE name=?", (name,)).fetchone())

    def enroll(self, name, confirm):
        secret = secrets.token_bytes(20)
        supplied = confirm(base64.b32encode(secret).decode("ascii"))
        step = int(self.clock())//30
        if not re.fullmatch("[0-9]{6}", supplied) or not hmac.compare_digest(code_at(secret,step), supplied):
            raise ValueError("Enrollment failed. Existing factor unchanged.")
        with closing(self.connect()) as db:
            db.execute("INSERT OR REPLACE INTO factors VALUES (?,?,?)", (name,secret,step))
            db.commit()

    def consume(self, name, supplied):
        if not isinstance(supplied,str) or not re.fullmatch("[0-9]{6}",supplied):
            return False
        step = int(self.clock())//30
        with closing(self.connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT secret,last_step FROM factors WHERE name=?", (name,)).fetchone()
            if not row or step <= row[1] or not hmac.compare_digest(code_at(row[0],step),supplied):
                return False
            db.execute("UPDATE factors SET last_step=? WHERE name=?", (step,name))
            db.commit()
            return True
