"""Synthetic subscriptions only. Never grants administrative roles."""
import json
import re
from contextlib import closing
from datetime import datetime, timezone
from monetization import preview
from promotions import quote


def validate_member(key, data, config):
    if not re.fullmatch(r"[a-z0-9_-]{3,40}", key):
        raise ValueError("Invalid identity")
    if set(data) != {"temporary","plan","actor","active","offer","until","cents","campaign"}:
        raise ValueError("Invalid fields")
    if type(data["temporary"]) is not bool or type(data["active"]) is not bool or type(data["cents"]) is not int or data["cents"] < 0:
        raise ValueError("Invalid membership")
    preview(config, data["plan"])
    if data["until"]:
        datetime.strptime(data["until"], "%Y-%m-%d")
    for field in ("offer","actor","campaign","until"):
        if not isinstance(data[field],str) or len(data[field])>128:
            raise ValueError("Invalid metadata")


def decode_member(row):
    return (row[0],json.loads(row[1])) if row else (0,dict(plan="explorer",temporary=False,active=True,
        offer="",until="",cents=0,campaign="",actor="system"))


def member(store, key):
    with closing(store.connect()) as db:
        row=db.execute("SELECT version,payload FROM records WHERE kind='member' AND id=?", (key,)).fetchone()
    return decode_member(row)


def effective(store, key, today):
    return resolve(member(store,key),store.pricing()[1],today)


def resolve(record, config, today):
    version, data=record
    data=dict(data)
    if data["until"] and data["until"] < today.isoformat():
        data.update(plan="explorer" if data["temporary"] else data["plan"],temporary=False,offer="",until="",cents=0)
    plan=preview(config,data["plan"])
    if not data["offer"]:
        data["cents"]=plan["monthly_cents"]
    return version, data, plan["features"] if data["active"] else []


def assign(store, key, actor, version, plan, code, active, campaign, today):
    config=store.pricing()[1]
    current, old, _=effective(store,key,today)
    if version!=current:
        raise ValueError("Reload member")
    data=dict(temporary=False,plan=plan,actor=actor,active=active,offer=code,until="",
              cents=preview(config,plan)["monthly_cents"],campaign=campaign)
    if campaign and campaign not in {c["id"] for c in store.list("campaign")}:
        raise ValueError("Unknown campaign")
    if (code,plan)==(old["offer"],old["plan"]):
        data.update(temporary=old["temporary"],until=old["until"],cents=old["cents"])
    elif code:
        raw={o["id"]:o["record"] for o in store.list("offer")}.get(code)
        if raw is None:
            raise ValueError("Offer unavailable")
        raw.pop("duration_days",None)
        q=quote(raw,config,today,old["active"] and old["plan"]!="explorer")
        if not q["eligible_preview"] or plan!=q["plan"]:
            raise ValueError("Offer unavailable")
        data.update(temporary=bool(q["benefit_end_inclusive"]),cents=q["preview_monthly_cents"],until=q["benefit_end_inclusive"] or
                    ("" if raw["kind"]=="grandfathered" else q["offer_end"]))
    validate_member(key,data,config)
    payload=json.dumps(data,sort_keys=True)
    with closing(store.connect()) as db:
        db.execute("BEGIN IMMEDIATE")
        row=db.execute("SELECT version,payload FROM records WHERE kind='member' AND id=?", (key,)).fetchone()
        if (row[0] if row else 0)!=version:
            raise ValueError("Version conflict")
        if row and json.loads(row[1])==data:
            return
        if campaign:
            for name, value in db.execute("SELECT id,payload FROM records WHERE kind='member'"):
                if name!=key and json.loads(value)["campaign"]==campaign:
                    raise ValueError("Already assigned")
        db.execute("INSERT OR REPLACE INTO records VALUES ('member',?,?,?)",(key,version+1,payload))
        db.execute("INSERT INTO audit(at,kind,id,version,before_json,after_json,actor) VALUES (?,'member',?,?,?,?,?)",
                   (datetime.now(timezone.utc).isoformat(),key,version+1,row[1] if row else None,payload,actor))
        db.commit()
