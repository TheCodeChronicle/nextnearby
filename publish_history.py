"""Retain observed development events across successful publication runs.
Never infer historical milestones from current status or missing records.
"""
import json
import hashlib
from pathlib import Path
from datetime import date
from publish_discovery import collect

ROOT=Path(__file__).resolve().parent

def merge(previous, observed):
    entries={}
    for event in [*previous,*observed]:
        identity=[event[k] for k in ("id","date","event")]+[event.get("previous_stage"),event.get("stage")]
        key=hashlib.sha256(json.dumps(identity,ensure_ascii=False).encode()).hexdigest()[:32]
        entries[key]={**event,"event_id":key}
    return sorted(entries.values(),key=lambda e:(e["date"],e["event_id"]),reverse=True)

def generate(root=ROOT,today=None):
    today=today or date.today()
    archive=root/"data"/"development_history.json"
    previous=json.loads(archive.read_text(encoding="utf-8")) if archive.exists() else []
    if not isinstance(previous,list):
        raise ValueError("Invalid history archive")
    rows=merge(previous,collect(root,today))
    archive.parent.mkdir(parents=True,exist_ok=True)
    archive.write_text(json.dumps(rows,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    folder=root/"docs"/"updates"
    folder.mkdir(parents=True,exist_ok=True)
    grouped={}
    for r in rows:
        grouped.setdefault(r["id"],[]).append(r)
    (folder/"history.json").write_text(json.dumps(grouped,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
    print("Retained observation events:",len(rows),"across projects:",len(grouped))

if __name__=="__main__":
    generate()
