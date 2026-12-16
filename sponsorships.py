"""Offline, test-only sponsorship campaign planning. Never publishes ads or bills."""
from datetime import date,timedelta
from urllib.parse import urlsplit
import re
from monetization import load

def campaign(raw,config):
    if config.get("mode")!="test" or config.get("billing_enabled") is not False:
        raise ValueError("Test mode only")
    if raw.get("mode")!="test" or raw.get("publish") is not False:
        raise ValueError("Campaign must remain unpublished")
    packages={p["id"]:p["monthly_cents"] for p in config["sponsorships"]}
    package=raw.get("package")
    if package not in packages:
        raise ValueError("Unknown package")
    scope={"town":"town","category":"category","featured_business":"town","county":"county","region":"region","exclusive_region":"region"}[package]
    if raw.get("scope")!=scope:
        raise ValueError("Placement scope mismatch")
    for key in ("id","target"):
        if not isinstance(raw.get(key),str) or not re.fullmatch(r"[a-z0-9-]{1,100}",raw[key]):
            raise ValueError("Invalid campaign identifier or target")
    for key,limit in (("sponsor",100),("headline",100),("description",250)):
        if not isinstance(raw.get(key),str) or not raw[key].strip() or len(raw[key])>limit:
            raise ValueError("Invalid creative")
    url=urlsplit(raw.get("url",""))
    if url.scheme!="https" or not url.hostname or url.username or url.password:
        raise ValueError("HTTPS destination required")
    start=date.fromisoformat(raw["start"])
    duration=raw.get("duration_days")
    end_value=raw.get("end")
    if (duration is None)==(end_value is None):
        raise ValueError("Choose end date or duration, not both")
    if duration is not None:
        if type(duration) is not int or not 1<=duration<=366:
            raise ValueError("Invalid campaign duration")
        end=start+timedelta(days=duration-1)
    else:
        end=date.fromisoformat(end_value)
    if not 0<=(end-start).days<366:
        raise ValueError("Invalid date range")
    if raw.get("state") not in ("draft","scheduled","paused","cancelled"):
        raise ValueError("Invalid campaign state")
    return {**raw,"start":start.isoformat(),"end":end.isoformat(),"duration_days":(end-start).days+1,"monthly_cents":packages[package],"disclosure":"Sponsored · Local partner","preview_only":True}

def status(c,today):
    if c["state"]!="scheduled":
        return c["state"]
    if today.isoformat()<c["start"]:
        return "upcoming"
    if today.isoformat()>c["end"]:
        return "ended"
    return "active preview"

def validate_schedule(campaigns):
    ids=set()
    for i,a in enumerate(campaigns):
        if a["id"] in ids:
            raise ValueError("Duplicate campaign ID")
        ids.add(a["id"])
        for b in campaigns[:i]:
            if a["state"]!="scheduled" or b["state"]!="scheduled":
                continue
            overlap=a["start"]<=b["end"] and b["start"]<=a["end"]
            same_region=a["scope"]==b["scope"]=="region" and a["target"]==b["target"]
            if overlap and same_region and "exclusive_region" in (a["package"],b["package"]):
                raise ValueError("Overlapping exclusive region campaigns")
    return campaigns
