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
