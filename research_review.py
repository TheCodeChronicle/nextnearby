"""Offline review gate for externally supplied research. Never publishes records."""
import argparse
import json
import re
from pathlib import Path
from urllib.parse import urlsplit
import unicodedata

ROOT = Path(__file__).resolve().parent

def norm(value):
    return " ".join(re.findall(r"[a-z0-9]+", unicodedata.normalize("NFKD", str(value or "")).lower()))

def county(value):
    return re.sub(r" county$", "", norm(value))

def registry(root):
    result = {}
    for path in sorted((root / "towns").glob("*.json")):
        row = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(row, dict) or not row.get("name"):
            continue
        raw = row.get("counties") or row.get("county")
        values = raw if isinstance(raw, list) else [raw]
        result.setdefault(norm(row["name"]), set()).update(county(v) for v in values if v)
    return result

def review(row, towns, projects):
    flags, matches = [], []
    place = norm(row.get("jurisdiction"))
    claimed = county(row.get("county"))
    etj = place.endswith(" etj")
    if etj:
        place = place[:-4]
        flags.append("confirm_etj_boundary")
    if place.endswith(" county"):
        if county(place) != claimed:
            flags.append("county_mismatch")
        flags.append("confirm_county_planning_authority")
    elif place not in towns:
        flags.append("unknown_jurisdiction")
    elif claimed not in towns[place]:
        flags.append("county_mismatch_or_cross_county")
    url = row.get("source_url") or ""
    try:
        parsed = urlsplit(url)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            flags.append("invalid_source_url")
    except ValueError:
        flags.append("invalid_source_url")
    # Known conflicting lead from the December research batch. A source domain
    # alone cannot establish geography; every record remains review-only.
    if norm(row.get("name")) == "danger von dempsey s":
        flags.append("known_out_of_state_lead")
    address = norm(row.get("address"))
    if re.search(r"\b(?:south dakota|aberdeen sd)\b", address):
        flags.append("explicit_out_of_state_address")
    if not address:
        flags.append("missing_address")
    if row.get("existing_match"):
        flags.append("reported_existing_match")
    for project in projects:
        reasons = []
        if norm(row.get("case_number")) and norm(row.get("case_number")) == norm(project.get("case_number")):
            reasons.append("case")
        if norm(row.get("parcel_id")) and norm(row.get("parcel_id")) == norm(project.get("parcel_id")):
            reasons.append("parcel")
        if norm(row.get("name")) and norm(row.get("name")) == norm(project.get("name")):
            reasons.append("name")
        if address and address == norm(project.get("address")):
            reasons.append("address")
        if reasons:
            matches.append({"id":project["id"],"signals":reasons})
    if matches:
        flags.append("possible_existing_match")
    return {"id":row.get("id"),"name":row.get("name"),"flags":sorted(set(flags)),
            "matches":matches,"publish":False,"status":"needs_review"}

def project_inventory(root):
    rows = []
    for path in sorted((root / "data").glob("*/projects.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            for key, value in data.items():
                if isinstance(value, dict):
                    rows.append(dict(value,id=path.parent.name+":"+key))
    return rows

def main():
    p = argparse.ArgumentParser()
    p.add_argument("inputs", nargs="+")
    p.add_argument("--out", required=True)
    args = p.parse_args()
    out = Path(args.out).resolve()
    if ROOT in out.parents or out == ROOT or out.suffix != ".json":
        p.error("output must be a JSON file outside the repository")
    towns, projects = registry(ROOT), project_inventory(ROOT)
    results = []
    for source in args.inputs:
        data = json.loads(Path(source).read_text(encoding="utf-8"))
        for row in data["records"]:
            results.append(review(row,towns,projects))
    with out.open("x", encoding="utf-8") as handle:
        json.dump({"publication_allowed":False,"records":results},handle,indent=2)
    print(f"{len(results)} records reviewed; none published")

if __name__ == "__main__":
    main()
