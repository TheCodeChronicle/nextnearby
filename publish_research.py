"""Publish research snapshots separately from live development listings."""
import json
from research_queue import flags, valid_source
from pathlib import Path
from urllib.parse import urlsplit
import render
ROOT=Path(__file__).resolve().parent
ALLOWED={"www.hillsboroughnc.gov","www.harnett.org","beta.harnett.org","www.fuquay-varina.org","mpvre.com"}
def eligible(r):
    if not isinstance(r, dict) or not valid_source(r.get("source")):
        return False
    url = urlsplit(r["source"])
    if url.scheme != "https" or url.hostname not in ALLOWED:
        return False
    if r.get("opening_verified") is not False:
        return False
    if r.get("publication_status") or not all(r.get(k) for k in ("name", "jurisdiction", "reported_stage", "source_freshness")):
        return False
    if set(flags(r)) & {"negative_status_review", "conflicting_evidence", "event_not_opening"}:
        return False
    return True

def main():
    rows=[]
    for path in sorted((ROOT/"research").glob("development-candidates-*.json")):
        data=json.loads(path.read_text())
        for r in data.get("records",[]):
            if not eligible(r): continue
            rows.append((data["as_of"],r))
    cards=[]
    for day,r in rows:
        cards.append('<article class="card"><p class="sub">'+render.esc(r["jurisdiction"])+'</p><h3>'+render.esc(r["name"])+'</h3><p>'+render.esc(r["reported_stage"])+'</p><p>Research snapshot: '+render.esc(day)+'. '+render.esc(r["source_freshness"])+'</p><p>Opening not verified.</p><a href="'+render.esc(r["source"])+'">Source evidence</a></article>')
    target=ROOT/"docs"/"research-leads"
    target.mkdir(parents=True,exist_ok=True)
    (target/"index.html").write_text('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Development research snapshots</title><style>'+render.CSS+'</style></head><body><div class="wrap"><header><p><a href="../">All towns</a></p><h1>Development research snapshots</h1><p class="lede">Historical research candidates, not live status confirmations. Excluded from verified business counts.</p></header>'+''.join(cards)+'</div></body></html>')
    print("Research snapshots:",len(rows))
if __name__=="__main__": main()
