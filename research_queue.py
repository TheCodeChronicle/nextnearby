"""Build a private review queue; never publish or modify source records."""
import argparse
import hashlib
import json
import re
import unicodedata
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlsplit

def normalize(value):
    value = unicodedata.normalize("NFKD", str(value or "").casefold())
    return " ".join(re.findall(r"[a-z0-9]+", value))

def area(value):
    value = normalize(value)
    return {"fuquay": "fuquay varina"}.get(value, value)

def valid_source(value):
    try:
        url = urlsplit(value)
        return url.scheme in ("https", "http") and bool(url.hostname)
    except (TypeError, ValueError, AttributeError):
        return False

def evidence_date_flags(row, as_of):
    raw = row.get("event_date")
    if not raw:
        return ["event_date_missing"]
    if not isinstance(raw, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
        return ["event_date_not_day_precision"]
    try:
        event = date.fromisoformat(raw)
    except ValueError:
        return ["event_date_invalid"]
    if event > as_of:
        return ["future_event_date"]
    if (as_of - event).days > 90:
        return ["older_event_review"]
    return []

def date_candidates(row):
    """Extract explicit dates as suggestions, never as verified event dates."""
    results = {}
    pattern = r"\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4}\b|\b\d{4}-\d{2}-\d{2}\b"
    for field in ("reported_stage", "source_freshness"):
        text = str(row.get(field) or "")
        for match in re.finditer(pattern, text, re.I):
            raw = match.group()
            try:
                value = date.fromisoformat(raw) if raw[0].isdigit() else datetime.strptime(raw.replace(",", ""), "%B %d %Y").date()
            except ValueError:
                continue
            context = text[max(0, match.start()-65):min(len(text), match.end()+65)]
            prefix = text[max(0, match.start()-45):match.start()]
            kind = "collection_reference" if re.search(r"(?:reviewed|checked|accessed|inspected|retrieved|located|indexed)(?:\s+on)?\s*$", prefix, re.I) else "unclassified_date"
            key = (field, value.isoformat(), kind)
            results[key] = {"date": value.isoformat(), "field": field, "kind": kind, "context": context}
    return list(results.values())

def aliases(value):
    value = str(value or "")
    parts = re.split(r"\s+\((?:formerly|fka|previously known as)\s+([^)]*)\)", value, flags=re.I)
    return {normalize(p) for p in parts if len(normalize(p)) >= 6}

def identifiers(row, fields):
    """Compare explicit identifiers only; keep leading zeroes and ignore placeholders."""
    found = set()
    for field in fields:
        raw = row.get(field)
        values = raw if isinstance(raw, list) else [raw]
        for value in values:
            if not isinstance(value, (str, int)) or isinstance(value, bool):
                continue
            token = re.sub(r"[^a-z0-9]", "", str(value).casefold())
            if len(token) >= 4 and any(c.isdigit() for c in token):
                found.add(token)
    return found

CASE_FIELDS = ("case_number", "number", "case")
PARCEL_FIELDS = ("parcel_id", "parcel_ids", "pin", "pins")

def flags(row):
    stage = str(row.get("reported_stage", "")).lower()
    out = []
    if not valid_source(row.get("source")):
        out.append("missing_source")
    if re.search(r"\b(denied|canceled|cancelled|withdrawn|halted|closed)\b", stage):
        out.append("negative_status_review")
    if re.search(r"conflict|disagree|discrepanc|reconcile|ambigu", stage):
        out.append("conflicting_evidence")
    if re.search(r"ribbon cutting|anniversary|new member", stage):
        out.append("event_not_opening")
    if row.get("opening_verified") is True:
        out.append("claimed_opening_review")
    if row.get("existing_project_key") or row.get("potential_existing_keys"):
        out.append("possible_existing_project")
    if re.search(r"pending|unverified|not verified|not independently|requires verification|under review", stage):
        out.append("verification_needed")
    return out

def build(root):
    root = Path(root)
    entries, errors = [], []
    files = sorted((root / "research").glob("development-candidates-*.json"))
    municipal = defaultdict(list)
    municipal_aliases = defaultdict(list)
    municipal_cases = defaultdict(set)
    municipal_parcels = defaultdict(set)
    for path in sorted((root / "data").glob("*/projects.json")):
        try:
            rows = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(rows, dict):
                raise ValueError("expected project dictionary")
            for key, row in rows.items():
                if isinstance(row, dict):
                    name = row.get("name") or key
                    municipality = area(path.parent.name)
                    municipal[(municipality, normalize(name))].append(key)
                    for token in identifiers(row, CASE_FIELDS):
                        municipal_cases[(municipality, token)].add(key)
                    for token in identifiers(row, PARCEL_FIELDS):
                        municipal_parcels[(municipality, token)].add(key)
                    for alias in aliases(name):
                        municipal_aliases[(municipality, alias)].append(key)
        except (OSError, ValueError) as exc:
            errors.append({"file": str(path.relative_to(root)), "error": str(exc)})
    for path in files:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            rows = data["records"]
            if not isinstance(rows, list):
                raise ValueError("expected records list")
        except (OSError, ValueError, KeyError, TypeError) as exc:
            errors.append({"file": str(path.relative_to(root)), "error": str(exc)})
            continue
        try:
            as_of = date.fromisoformat(data.get("as_of", ""))
        except (TypeError, ValueError):
            as_of = date.today()
        for index, row in enumerate(rows):
            if not isinstance(row, dict) or not row.get("name") or not row.get("jurisdiction"):
                errors.append({"file": path.name, "index": index, "error": "missing record identity"})
                continue
            name, jurisdiction = str(row["name"]), str(row["jurisdiction"])
            group = (area(jurisdiction), normalize(name))
            key = hashlib.sha256(json.dumps([path.name, index, name, jurisdiction], ensure_ascii=False).encode()).hexdigest()[:24]
            f = flags(row) + evidence_date_flags(row, as_of)
            candidates = date_candidates(row)
            if not row.get("event_date") and any(c["kind"] == "unclassified_date" for c in candidates):
                f.append("explicit_date_candidate_review")
            matches = municipal.get(group, [])
            if matches:
                f.append("exact_municipal_name_match")
            alias_matches = sorted({k for a in aliases(name) for k in municipal_aliases.get((area(jurisdiction), a), [])} - set(matches))
            if alias_matches:
                f.append("possible_renamed_project")
            case_matches = sorted({k for token in identifiers(row, CASE_FIELDS) for k in municipal_cases.get((group[0], token), ())})
            parcel_matches = sorted({k for token in identifiers(row, PARCEL_FIELDS) for k in municipal_parcels.get((group[0], token), ())})
            if case_matches:
                f.append("possible_case_identifier_match")
            if parcel_matches:
                f.append("possible_parcel_identifier_match")
            entries.append({"municipal_case_matches": case_matches, "municipal_parcel_matches": parcel_matches,
                "date_candidates": candidates, "event_date": row.get("event_date"), "research_as_of": as_of.isoformat(),
                "source_freshness_note": row.get("source_freshness"),
                "municipal_alias_matches": alias_matches, "id": key, "file": path.name, "index": index, "name": name,
                "jurisdiction": jurisdiction, "source": row.get("source"),
                "reported_stage": row.get("reported_stage"), "flags": sorted(set(f)),
                "municipal_exact_matches": matches, "review_status": "pending_manual_review"})
    groups = defaultdict(list)
    for item in entries:
        groups[(area(item["jurisdiction"]), normalize(item["name"]))].append(item)
    for items in groups.values():
        if len(items) > 1:
            for item in items:
                item["flags"] = sorted(set(item["flags"] + ["possible_research_duplicate"]))
                item["related_ids"] = [other["id"] for other in items if other["id"] != item["id"]]
    priorities = {"missing_source": 0, "negative_status_review": 0, "conflicting_evidence": 0,
                  "claimed_opening_review": 1, "event_not_opening": 1}
    entries.sort(key=lambda e: (min((priorities.get(f, 2) for f in e["flags"]), default=2),
                                area(e["jurisdiction"]), normalize(e["name"]), e["id"]))
    return {"schema_version": 1, "publication_allowed": False, "files_examined": len(files),
            "record_count": len(entries), "flags": dict(sorted(Counter(f for e in entries for f in e["flags"]).items())),
            "errors": errors, "records": entries}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    root = args.root.resolve()
    if output == root or root in output.parents:
        raise SystemExit("Choose an output outside the repository to avoid accidental publication.")
    queue = build(root)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(queue, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k:v for k,v in queue.items() if k != "records"}, indent=2))
    return int(bool(queue["errors"]))

if __name__ == "__main__":
    raise SystemExit(main())
