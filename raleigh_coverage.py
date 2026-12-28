"""Coverage report for the Owner Command Center: every count carries the record keys behind it."""
import json
import re
import sys
from datetime import date

# Matched only against a record's own name and description. A match means the street is named,
# not that a boundary was checked, so unmatched records stay untagged.
CORRIDORS = {
    "Capital Boulevard": r"capital (blvd|boulevard)", "New Bern Avenue": r"new bern",
    "Hillsborough Street": r"hillsborough (st|street)\b", "Six Forks Road": r"six forks",
    "Wake Forest Road": r"wake forest (rd|road)\b", "Glenwood Avenue": r"glenwood",
    "Falls of Neuse": r"falls of (the )?neuse", "Western Boulevard": r"western (blvd|boulevard)",
    "Brier Creek": r"brier creek", "North Hills": r"north hills",
}


def build(projects, today):
    out = {"generated": today.isoformat(), "total": len(projects), "by_group": {}, "by_status": {},
           "by_corridor": {}, "no_corridor_match": [], "upcoming_hearings": []}
    for key, r in sorted(projects.items()):
        out["by_group"].setdefault(r.get("group") or "unknown", []).append(key)
        out["by_status"].setdefault((r.get("status") or "unknown").capitalize(), []).append(key)
        text = f"{r.get('name') or ''} {r.get('description') or ''}".lower()
        hits = [c for c, rx in CORRIDORS.items() if re.search(rx, text)]
        for c in hits:
            out["by_corridor"].setdefault(c, []).append(key)
        if not hits:
            out["no_corridor_match"].append(key)
        if (r.get("hearing_date") or "") >= today.isoformat():
            out["upcoming_hearings"].append({"key": key, "date": r["hearing_date"], "name": r.get("name")})
    return out


if __name__ == "__main__":
    with open("data/raleigh/projects.json") as f:
        json.dump(build(json.load(f), date.today()), sys.stdout, indent=1)
