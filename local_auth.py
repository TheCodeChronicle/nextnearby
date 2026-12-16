"""Single-process synthetic account authentication for loopback tests only."""
import hashlib
import hmac
import secrets
import time
import re
from collections import deque

PERMISSIONS={
    "owner":frozenset(("admin_read","pricing_write","campaign_write","offer_write")),
    "admin":frozenset(("admin_read","campaign_write","offer_write")),
    "customer":frozenset(),
    "partner":frozenset(),
}

def password_hash(password,salt):
    return hashlib.scrypt(password.encode("utf-8"),salt=salt,n=16384,r=8,p=1,dklen=32)

class Auth:
    def __init__(self,clock=time.monotonic,ttl=1800):
        self.clock=clock
        self.ttl=ttl
        self.accounts={}
        self.sessions={}
        self.failures=deque()
        self.dummy_salt=secrets.token_bytes(16)
    def add(self,username,password,role):
        if not isinstance(username,str) or not re.fullmatch(r"[a-z0-9_-]{3,40}",username) or username in self.accounts:
            raise ValueError("Invalid or duplicate test username")
        if role not in PERMISSIONS or not isinstance(password,str) or not 12<=len(password)<=128:
            raise ValueError("Invalid role or test password")
        salt=secrets.token_bytes(16)
        self.accounts[username]=(role,salt,password_hash(password,salt))
    def _factor_ok(self,username,role,code):
        # In-memory unit fixture only. The portal requires a persistent Directory.
        return True

    def login(self,username,password,code=""):
        now=self.clock()
        while self.failures and self.failures[0]<=now-60:self.failures.popleft()
        if len(self.failures)>=5:return None
        if not isinstance(password,str) or len(password)>128 or not isinstance(username,str) or len(username)>40:
            self.failures.append(now)
            return None
        account=self.accounts.get(username)
        candidate=password_hash(password,account[1] if account else self.dummy_salt)
        if (not account or not hmac.compare_digest(candidate,account[2])
                or not self._factor_ok(username,account[0],code)):
            self.failures.append(now)
            return None
        self.sessions={k:v for k,v in self.sessions.items() if v[1]>now}
        if len(self.sessions)>=100:return None
        token=secrets.token_urlsafe(32)
        key=hashlib.sha256(token.encode()).digest()
        self.sessions[key]=(username,now+self.ttl,secrets.token_urlsafe(32))
        return token
    def session(self,token):
        if not isinstance(token,str) or len(token)>128:return None
        key=hashlib.sha256(token.encode()).digest()
        entry=self.sessions.get(key)
        if not entry:return None
        username,expires,csrf=entry
        if expires<=self.clock():
            self.sessions.pop(key,None)
            return None
        account=self.accounts.get(username)
        if not account:return None
        return {"username":username,"role":account[0],"csrf":csrf}
    def permits(self,token,permission):
        s=self.session(token)
        return bool(s and permission in PERMISSIONS[s["role"]])
    def logout(self,token):
        if isinstance(token,str) and len(token)<=128:
            self.sessions.pop(hashlib.sha256(token.encode()).digest(),None)
