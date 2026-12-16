"""Local test-only campaign and offer store. Never handles real customer accounts."""
import json
from copy import deepcopy
import sqlite3
from pathlib import Path
from datetime import datetime,timezone
from contextlib import closing
from monetization import load,validate
from promotions import normalize_offer
from sponsorships import campaign,validate_schedule

ROOT=Path(__file__).resolve().parent

class Store:
    def __init__(self,path):
        self.path=Path(path).resolve()
        if self.path==ROOT or ROOT in self.path.parents:
            raise ValueError("Database must be outside repository")
        self.config=load()
        with closing(self.connect()) as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS records (
                    kind TEXT NOT NULL, id TEXT NOT NULL, version INTEGER NOT NULL,
                    payload TEXT NOT NULL, PRIMARY KEY(kind,id));
                CREATE TABLE IF NOT EXISTS audit (
                    seq INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT NOT NULL,
                    kind TEXT NOT NULL, id TEXT NOT NULL, version INTEGER NOT NULL,
                    before_json TEXT, after_json TEXT NOT NULL);
            """)
            if "actor" not in {r[1] for r in db.execute("PRAGMA table_info(audit)")}:
                db.execute("ALTER TABLE audit ADD COLUMN actor TEXT NOT NULL DEFAULT 'legacy'")
    def connect(self):
        return sqlite3.connect(self.path,timeout=10)
    def pricing(self):
        with closing(self.connect()) as db:
            row=db.execute("SELECT version,payload FROM records WHERE kind='pricing' AND id='membership'").fetchone()
            return (row[0],validate(json.loads(row[1]))) if row else (0,deepcopy(self.config))
    def save_pricing(self,plans,expected_version,*,actor="local"):
        if type(expected_version) is not int or expected_version<0:
            raise ValueError("Expected version required")
        config=deepcopy(self.config)
        allowed={f for p in config["plans"] for f in p["features"]}
        if not isinstance(plans,list) or any(not isinstance(p,dict) for p in plans):
            raise ValueError("Invalid plans")
        if [p.get("id") for p in plans]!=[p["id"] for p in config["plans"]]:
            raise ValueError("Invalid plan identities")
        for base,p in zip(config["plans"],plans):
            features=p.get("features")
            if not isinstance(features,list) or any(not isinstance(f,str) or f not in allowed for f in features):
                raise ValueError("Unknown feature")
            if len(set(features))!=len(features):
                raise ValueError("Duplicate features")
            base.update(monthly_cents=p["monthly_cents"],saved_limit=p["saved_limit"],town_limit=p["town_limit"],features=features)
        validate(config)
        payload=json.dumps(config,sort_keys=True,ensure_ascii=False)
        with closing(self.connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("SELECT version,payload FROM records WHERE kind='pricing' AND id='membership'").fetchone()
            version=row[0] if row else 0
            if version!=expected_version:
                raise ValueError("Version conflict; reload pricing")
            before=row[1] if row else json.dumps(self.config,sort_keys=True,ensure_ascii=False)
            if before==payload:
                return version
            # Reject changes that invalidate existing test offers.
            for (stored,) in db.execute("SELECT payload FROM records WHERE kind='offer'"):
                raw=json.loads(stored)
                raw.pop("duration_days",None)
                normalize_offer(raw,config)
            version+=1
            db.execute("INSERT INTO records VALUES (?,?,?,?) ON CONFLICT(kind,id) DO UPDATE SET version=excluded.version,payload=excluded.payload",("pricing","membership",version,payload))
            db.execute("INSERT INTO audit(at,kind,id,version,before_json,after_json,actor) VALUES (?,?,?,?,?,?,?)",
                       (datetime.now(timezone.utc).isoformat(),"pricing","membership",version,before,payload,actor))
            db.commit()
            return version
    def save(self,kind,raw,expected_version,*,actor="local"):
        if type(expected_version) is not int or expected_version<0:
            raise ValueError("Expected version required")
        if kind=="campaign":
            normalized=campaign(raw,self.config)
            key=normalized["id"]
            fields=("id","package","scope","target","sponsor","headline","description","url","start","end","duration_days","state","mode","publish","monthly_cents","disclosure","preview_only")
        elif kind=="offer":
            normalized=normalize_offer(raw,self.pricing()[1])
            key=normalized["code"]
            fields=("code","kind","plan","value","start","end","duration_days","benefit_days","existing_member_only","state","mode","enabled_live","preview_only")
        else:
            raise ValueError("Unknown record kind")
        # Allowlist fields: never store arbitrary customer information or secrets.
        normalized={k:normalized[k] for k in fields if k in normalized}
        payload=json.dumps(normalized,sort_keys=True,ensure_ascii=False)
        with closing(self.connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            old=db.execute("SELECT version,payload FROM records WHERE kind=? AND id=?",(kind,key)).fetchone()
            version=old[0] if old else 0
            if version!=expected_version:
                raise ValueError("Version conflict; reload record")
            if kind=="campaign":
                other=[json.loads(r[0]) for r in db.execute("SELECT payload FROM records WHERE kind=? AND id<>?",(kind,key))]
                validate_schedule(other+[normalized])
            if old and old[1]==payload:
                return version
            version+=1
            db.execute("INSERT INTO records VALUES (?,?,?,?) ON CONFLICT(kind,id) DO UPDATE SET version=excluded.version,payload=excluded.payload",(kind,key,version,payload))
            db.execute("INSERT INTO audit(at,kind,id,version,before_json,after_json,actor) VALUES (?,?,?,?,?,?,?)",
                       (datetime.now(timezone.utc).isoformat(),kind,key,version,old[1] if old else None,payload,actor))
            db.commit()
            return version
    def list(self,kind):
        if kind not in ("campaign","offer"):
            raise ValueError("Unknown record kind")
        with closing(self.connect()) as db:
            return [{"id":r[0],"version":r[1],"record":json.loads(r[2])} for r in db.execute("SELECT id,version,payload FROM records WHERE kind=? ORDER BY id",(kind,))]
    def history(self,kind,key):
        with closing(self.connect()) as db:
            return [{"actor":r[4],"at":r[0],"version":r[1],"before":json.loads(r[2]) if r[2] else None,"after":json.loads(r[3])} for r in db.execute("SELECT at,version,before_json,after_json,actor FROM audit WHERE kind=? AND id=? ORDER BY seq",(kind,key))]
