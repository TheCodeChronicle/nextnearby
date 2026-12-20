"""Publish dated observations from municipal development records, not opening claims."""
import json
import hashlib
from datetime import date, timedelta
from pathlib import Path
from publish_regions import page
import render

ROOT=Path(__file__).resolve().parent

def observations(p,today):
    events=[]
    for field,kind in (("first_seen","Record added"),("status_changed","Recorded status changed")):
        if field=="first_seen" and p.get("baseline"):
            continue
        raw=p.get(field)
        try:
            day=date.fromisoformat(raw)
        except (TypeError,ValueError):
            continue
        if today-timedelta(days=90)<=day<=today:
            events.append({"date":day.isoformat(),"event":kind,"stage":(p.get("status") or "unknown") if field=="status_changed" else None,"previous_stage":p.get("previous_status") if field=="status_changed" else None})
    return events

def collect(root,today):
    rows=[]
    for path in sorted((root/"towns").glob("*.json")):
        town=json.loads(path.read_text())
        slug=town["slug"]
        source=root/"data"/slug/"projects.json"
        if not source.is_file() or not (root/"docs"/slug/"index.html").is_file():
            continue
        for key,p in json.loads(source.read_text()).items():
            if not p.get("name") or render.project_group(p) not in {"business","homes","other"}:
                continue
            for event in observations(p,today):
                rows.append(dict(id=hashlib.sha256((slug+"\\0"+str(key)).encode()).hexdigest()[:32],name=p["name"],town=town["name"],slug=slug,group=render.project_group(p),**event))
    return sorted(rows,key=lambda r:(r["date"],r["id"],r["event"]),reverse=True)

def generate(root=ROOT,today=None):
    today=today or date.today()
    folder=root/"docs"/"updates"
    folder.mkdir(parents=True,exist_ok=True)
    rows=collect(root,today)
    (folder/"events.json").write_text(json.dumps(rows,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
    body="""<p>Recent changes observed by NextNearby in the last 90 days. Observation dates are not necessarily approval, construction or opening dates. Only the latest recorded status change per project is included; this is not a complete history.</p>
<section aria-labelledby="digest-heading"><h2 id="digest-heading">Community development digest</h2><p>See what the tracker observed recently. Dates are record observations, not opening dates.</p><div class="filter-grid"><div><label for="update-period">Time range</label><select id="update-period"><option value="7">Last 7 days</option><option value="30">Last 30 days</option><option value="90" selected>Last 90 days</option></select></div><div><label for="update-town">Community</label><select id="update-town"><option value="">All communities</option></select></div></div><label for="update-query">Find a project</label><input id="update-query" type="search" placeholder="Business, housing or project name" maxlength="150"><p id="update-freshness" role="status"></p><div class="grid" id="update-summary" aria-label="Digest totals"></div></section>
<div class="filter-grid"><div><label for="update-kind">Update type</label><select id="update-kind"><option value="">All updates</option><option>Record added</option><option>Recorded status changed</option></select></div><div><label for="update-group">Development type</label><select id="update-group"><option value="">All developments</option><option value="business">Businesses</option><option value="homes">Housing</option><option value="other">Other</option></select></div></div>
<label class="following-filter"><input id="update-following" type="checkbox"> Only my towns</label><p id="update-count" role="status">Loading updates…</p><div id="update-results" class="grid"></div><p><button id="update-more" hidden type="button">Show more</button></p><script src="../my-towns.js" defer></script><script src="updates.js" defer></script>"""
    (folder/"index.html").write_text(page("Development updates",body,"../"),encoding="utf-8")
    print("Recent observation events:",len(rows))
if __name__=="__main__":
    generate()
