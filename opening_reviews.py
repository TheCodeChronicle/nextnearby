"""Editorial decisions keyed by the exact published project and location."""
import json
import re
from datetime import date
from urllib.parse import urlsplit


def load_reviews(root):
    path=root/"opening-reviews.json"
    reviews={}
    if not path.exists():
        return reviews
    for item in json.loads(path.read_text()):
        key=item["id"]
        url=urlsplit(item["source"])
        if (not re.fullmatch("[a-f0-9]{32}",key) or key in reviews or
            url.scheme!="https" or not url.hostname or url.username is not None or
            item["authority"] not in ("business","municipality") or
            item["decision"] not in ("opened","withdrawn") or
            any(not item[k].strip() for k in ("name","slug","site","reviewer"))):
            raise ValueError("Invalid opening review")
        date.fromisoformat(item["checked"])
        reviews[key]=item
    return reviews


def evidence(reviews,row,project,today):
    item=reviews.get(row["id"])
    if not item or item["decision"]!="opened" or row["group"]!="business":
        return {}
    if any(item[k]!=row[k] for k in ("slug","name")):
        return {}
    if item["site"]!=(project.get("site_address") or project.get("project_address")):
        return {}
    if not 0<=(today-date.fromisoformat(item["checked"])).days<=90:
        return {}
    return dict(opening="Opening confirmed as of "+item["checked"],opening_source=item["source"])


def load_reports(root):
    path=root/"municipal-opening-reports.json"
    if not path.exists():
        return {}
    rows=json.loads(path.read_text(encoding="utf-8"))
    reports={}
    for row in rows:
        key=row["id"]
        if (not re.fullmatch("[a-f0-9]{32}",key) or key in reports or
                not re.fullmatch("[a-f0-9]{64}",row["fingerprint"])):
            raise ValueError("Invalid municipal opening evidence")
        date.fromisoformat(row["checked"])
        reports[key]=row
    return reports


def fingerprint(project):
    import hashlib
    fields=["id","name","lat","lon","description","group","status"]
    payload=json.dumps([project.get(field) for field in fields],separators=(",",":"))
    return hashlib.sha256(payload.encode()).hexdigest()


def publication(reviews,reports,row,project,today):
    """Editorial decisions including withdrawals always override municipal statements."""
    if row["id"] in reviews:
        return evidence(reviews,row,project,today)
    report=reports.get(row["id"])
    if not report or row["slug"]!="wendell" or row["group"]!="business":
        return {}
    oid=project.get("id")
    if (type(oid) is not int or row["name"]!=project.get("name") or
            report["fingerprint"]!=fingerprint(project) or
            not 0<=(today-date.fromisoformat(report["checked"])).days<=90):
        return {}
    source=("https://services5.arcgis.com/eqafRVo2WxMvxwGw/arcgis/rest/services/"
            "Development_Projects_20250808/FeatureServer/0/query?objectIds="+str(oid)+
            "&outFields=OBJECTID%2CPROJECT_NAME%2CDESCRIPTION%2CDEV_STATUS&returnGeometry=false&f=pjson")
    return dict(opening="Town reports opened · Source checked "+report["checked"],
                opening_source=source,opening_authority="municipality")


def report_health(reports, reviews, rows, today):
    """Account for each municipal attestation without extending its review date."""
    published={r["id"] for r in rows if r.get("opening_authority")=="municipality"}
    indexed={r["id"] for r in rows}
    counts=dict(current=0,due_in_seven_days=0,expired=0,overridden=0,
                missing=0,changed=0,future=0)
    for key,report in reports.items():
        age=(today-date.fromisoformat(report["checked"])).days
        if key in reviews:
            reason="overridden"
        elif key not in indexed:
            reason="missing"
        elif age<0:
            reason="future"
        elif age>90:
            reason="expired"
        elif key not in published:
            reason="changed"
        else:
            reason="due_in_seven_days" if age>=83 else "current"
        counts[reason]+=1
    return counts
