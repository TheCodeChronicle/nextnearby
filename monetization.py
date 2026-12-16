"""Test-mode pricing and entitlement previews. Not a payment or authorization system."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PLAN_IDS=("explorer","plus","pro","business")
PACKAGES=("town","category","featured_business","county","region","exclusive_region")

def validate(config):
    if config.get("schema_version")!=1 or config.get("mode")!="test" or config.get("billing_enabled") is not False or config.get("enforcement_enabled") is not False:
        raise ValueError("Only disabled-billing, non-enforcing test mode is supported")
    plans=config["plans"]
    if tuple(p["id"] for p in plans)!=PLAN_IDS:
        raise ValueError("Invalid plan order or duplicate plans")
    previous=-1
    for p in plans:
        cents=p["monthly_cents"]
        if type(cents) is not int or cents<0 or cents<=previous:
            raise ValueError("Invalid price")
        previous=cents
        if not isinstance(p["features"],list) or not all(isinstance(f,str) and f for f in p["features"]):
            raise ValueError("Invalid features")
        for key in ("saved_limit","town_limit"):
            value=p[key]
            if value is not None and (type(value) is not int or value<0):
                raise ValueError("Invalid limit")
    if plans[0]["monthly_cents"]!=0:
        raise ValueError("Free plan must remain free")
    packages=config["sponsorships"]
    if tuple(p["id"] for p in packages)!=PACKAGES:
        raise ValueError("Invalid sponsorship packages")
    if any(type(p["monthly_cents"]) is not int or p["monthly_cents"]<=0 for p in packages):
        raise ValueError("Invalid sponsorship price")
    for flag in ("public_access_unchanged","sponsor_disclosure_required","sponsors_cannot_change_editorial_records","commercial_reuse_review_required"):
        if config["policy"].get(flag) is not True:
            raise ValueError("Required safeguard missing")
    return config

def load(root=ROOT):
    return validate(json.loads((root/"monetization.json").read_text()))

def preview(config,plan):
    validate(config)
    features=set()
    for p in config["plans"]:
        features.update(p["features"])
        if p["id"]==plan:
            return {**p,"features":sorted(features),"preview_only":True}
    raise ValueError("Unknown plan")

def scenario(config,members,sponsors):
    validate(config)
    totals={}
    for kind,items,counts in (("members",config["plans"],members),("sponsors",config["sponsorships"],sponsors)):
        if set(counts)-{p["id"] for p in items}:
            raise ValueError("Unknown plan or package")
        if any(type(v) is not int or v<0 for v in counts.values()):
            raise ValueError("Invalid count")
        totals[kind+"_cents"]=sum(p["monthly_cents"]*counts.get(p["id"],0) for p in items)
    totals["gross_monthly_cents"]=sum(totals.values())
    return totals
