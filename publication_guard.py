"""Guard generated municipal data against unexpectedly destructive refreshes."""
import argparse
import json
import subprocess
from pathlib import Path

FILES = ("docs/search/projects.json", "docs/business-verification/registry.json")

def identifiers(data, name):
    rows = data if name == FILES[0] else data.get("businesses") if isinstance(data, dict) else None
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"{name}: empty or invalid records")
    ids = set()
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("id"), str) or not row["id"].strip() or row["id"] in ids:
            raise ValueError(f"{name}: missing or duplicate record ID")
        ids.add(row["id"])
    return ids

def compare(before, after, name):
    old, new = identifiers(before, name), identifiers(after, name)
    removed = old - new
    # Block any bulk loss even when replacement records mask the drop in total.
    # Small legitimate removals remain visible in the report.
    limit = max(5, len(old) // 20)
    return {"dataset": name, "before": len(old), "after": len(new),
            "added": len(new-old), "removed": len(removed),
            "removal_limit": limit, "removed_ids": sorted(removed),
            "blocked": len(removed) >= limit or len(new) < len(old) * 0.95}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", default="HEAD")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    reports = []
    for name in FILES:
        previous = subprocess.check_output(["git", "show", args.baseline+":"+name])
        reports.append(compare(json.loads(previous), json.loads(Path(name).read_text()), name))
    Path(args.output).write_text(json.dumps({"datasets": reports}, indent=2))
    for report in reports:
        print(report["dataset"], "added", report["added"], "removed", report["removed"],
              "BLOCKED" if report["blocked"] else "PASS")
    return int(any(report["blocked"] for report in reports))

if __name__ == "__main__":
    raise SystemExit(main())
