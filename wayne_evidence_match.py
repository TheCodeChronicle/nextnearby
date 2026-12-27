"""Suggest evidence-to-project matches for manual review; never publish."""
import argparse
import json
import re
from pathlib import Path
from research_queue import normalize, area, identifiers, aliases, CASE_FIELDS, PARCEL_FIELDS
from wayne_source_health import safe

CASE = re.compile(r"\b(?:SU|CZ|RZ|SUP|ZMA)[ -]\d{1,4}[ -]\d{2,4}\b", re.I)
def case_tokens(value):
    return {re.sub(r"[^a-z0-9]", "", m.group().casefold()) for m in CASE.finditer(str(value or ""))}

PARCEL = re.compile(r"\b(?:parcel(?:\s+(?:id|number|no\.?))?|PIN)\s*[:#]?\s*([0-9][0-9A-Z-]{5,29})\b", re.I)
def parcel_tokens(value):
    return {re.sub(r"[^a-z0-9]", "", m.group(1).casefold()) for m in PARCEL.finditer(str(value or ""))}

def name_variants(row):
    name = row.get("name", "")
    values = set(aliases(name))
    values.add(normalize(CASE.sub("", name)))
    extra = row.get("aliases", [])
    if isinstance(extra, list):
        values.update(normalize(x) for x in extra if isinstance(x, str))
    return sorted(v for v in values if len(v) >= 8 and len(v.split()) >= 2 and v != normalize(name))

def project_index(root):
    catalog = json.loads((root / "regions.json").read_text(encoding="utf-8"))
    region = next(r for r in catalog["regions"] if r["id"] == "nc-wayne")
    allowed = {area(catalog["places"][p]["name"]) for p in region["place_ids"]} | {"wayne county"}
    staged = json.loads((root / "research/development-candidates-wayne.json").read_text(encoding="utf-8"))
    if staged.get("publication_allowed") is not False:
        raise ValueError("Staging boundary violated")
    result = []
    def add(row, jurisdiction, key, origin):
        name = row.get("name") or key
        if area(jurisdiction) not in allowed or not isinstance(name, str):
            return
        result.append({"name":name, "jurisdiction":jurisdiction, "key":key, "origin":origin,
                       "cases": sorted(identifiers(row, CASE_FIELDS) | case_tokens(name)),
                       "parcels": sorted(identifiers(row, PARCEL_FIELDS)), "aliases": name_variants(dict(row, name=name))})
    for i, row in enumerate(staged["records"]):
        add(row, row["jurisdiction"], str(i), "research")
    for path in sorted((root / "data").glob("*/projects.json")):
        if area(path.parent.name) not in allowed:
            continue
        rows = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(rows, dict):
            raise ValueError("Expected project dictionary")
        for key,row in rows.items():
            if isinstance(row, dict):
                add(row, path.parent.name, key, "existing_project")
    return result

def match(excerpt, projects, jurisdiction=None):
    normalized = normalize(excerpt)
    cases = case_tokens(excerpt)
    parcels = parcel_tokens(excerpt)
    matches = []
    for p in projects:
        if jurisdiction and area(p['jurisdiction']) != area(jurisdiction):
            continue
        reasons = []
        name = normalize(p["name"])
        if len(name) >= 8 and len(name.split()) >= 2 and (" " + name + " ") in (" " + normalized + " "):
            reasons.append("exact_name_phrase")
        if cases.intersection(p["cases"]):
            reasons.append("explicit_case_reference")
        if parcels.intersection(p.get("parcels", [])):
            reasons.append("explicit_parcel_reference")
        if any((" " + a + " ") in (" " + normalized + " ") for a in p.get("aliases", [])):
            reasons.append("project_alias_phrase")
        if reasons:
            matches.append({k:p[k] for k in ("name","jurisdiction","key","origin")} | {"reasons":reasons,"jurisdiction_confirmed":False})
    return matches

POLICY = re.compile(r"\b(?:shall|must|policy\s+\d|action\s+\d|sec\.\s*\d|ordinance|whenever possible|requirements of this article)\b", re.I)
def relevance(excerpt, matches):
    if matches or case_tokens(excerpt) or parcel_tokens(excerpt):
        return "project_reference"
    if POLICY.search(excerpt):
        return "policy_context"
    return "unresolved_context"

def build(report, projects):
    if report.get("publication_allowed") is not False:
        raise ValueError("Publication boundary violated")
    rows = []
    for field, freshness in (("review_groups","current"),("retained_review_groups","stale")):
        for group in report.get(field, []):
            urls = [u for u in group.get("urls",[]) if safe(u)]
            if not urls:
                continue
            for evidence in group.get("evidence", []):
                excerpt = evidence["excerpt"]
                matches = match(excerpt, projects)
                # Source pages may cover multiple towns; never infer jurisdiction from host alone.
                rows.append({"sha256":group["sha256"],"urls":urls,"page":evidence["page"],
                    "excerpt":excerpt,"categories":evidence["categories"],"freshness":freshness,
                    "relevance":relevance(excerpt,matches),"matches":matches,"review_status":"possible_match" if matches else "unmatched",
                    "claim_verified":False,"manual_review":True})
    return {"publication_allowed":False,"collection_status":report.get("collection_status","unknown"),
        "indexed_projects":len(projects),"evidence_count":len(rows),
        "matched_count":sum(bool(r["matches"]) for r in rows),
        "relevance_counts":{k:sum(r["relevance"]==k for r in rows) for k in ("project_reference","policy_context","unresolved_context")},"records":rows}

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--review",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a = p.parse_args()
    root = Path(__file__).resolve().parent
    if a.output.resolve() == root or root in a.output.resolve().parents:
        raise SystemExit("Output must be outside repository")
    result = build(json.loads(a.review.read_text(encoding="utf-8")),project_index(root))
    a.output.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print("Indexed projects:",result["indexed_projects"])
    print("Evidence rows:",result["evidence_count"])
    print("Possible matches:",result["matched_count"])
