"""Independent business observations keyed by exact town and application."""
import json
from pathlib import Path
from datetime import date,timedelta
from urllib.parse import urlsplit
ROOT=Path(__file__).resolve().parent
LABELS={"under_review":"Site plan under review · opening unconfirmed","open":"Verified open","coming_soon":"Coming soon — opening date TBD","announced":"Announced tenant — opening not confirmed"}
def tenants(town,record,today=None,root=ROOT):
    today=today or date.today()
    source=root/"verified_tenants.json"
    if not source.exists():return []
    entries=json.loads(source.read_text()).get(town,{})
    key=str(record.get("number") or "").upper()
    if not key and type(record.get("id")) is int:key="oid:"+str(record["id"])
    rows=entries.get(key,[])
    seen=set()
    result=[]
    for r in rows:
        if r["id"] in seen or r["status"] not in LABELS or urlsplit(r["source"]).scheme!="https":
            raise ValueError("Invalid tenant evidence")
        seen.add(r["id"])
        day=date.fromisoformat(r["verified"])
        if day>today:continue
        stale=today-day>timedelta(days=90)
        result.append({**r,"label":("Last reported: "+LABELS[r["status"]]+" (review due)") if stale else LABELS[r["status"]],"review_due":stale})
    return result
