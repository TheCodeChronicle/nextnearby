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

def trace_removals(before, removed, root, baseline=None):
    """Match prior published identity and evidence without inferring closure."""
    from datetime import date
    from publish_search import tracking_id
    from source_records import public_url

    wanted = set(removed)
    pending = {row["id"]: row for row in before if row["id"] in wanted}
    verified = {}
    if not wanted:
        return verified
    for path in sorted((root / "data").glob("*/project-archive.json")):
        slug = path.parent.name
        if not any(row.get("slug") == slug for row in pending.values()):
            continue
        prior = {}
        if baseline:
            relative = path.relative_to(root).as_posix()
            if subprocess.check_output(["git", "ls-tree", baseline, "--", relative], cwd=root):
                prior = json.loads(subprocess.check_output(
                    ["git", "show", baseline + ":" + relative], cwd=root))
        for key, history in json.loads(path.read_text()).items():
            uid = tracking_id(slug, key)
            row = pending.get(uid)
            if not row or row.get("slug") != slug or not history:
                continue
            previous = prior.get(key, [])
            if len(history) <= len(previous) or history[:len(previous)] != previous:
                continue
            event = history[-1]
            project = event["project"]
            if (project.get("key", key) != key or project.get("name") != row.get("name")
                    or not row.get("record_source")
                    or public_url(row["town"], project) != row["record_source"]):
                continue
            verified[uid] = {"key": key, "absent_on": date.fromisoformat(event["absent_on"]).isoformat()}
    return verified


def check_archives(report, before, root, baseline=None):
    archived = trace_removals(before, report["removed_ids"], root, baseline)
    report["archived"] = archived
    report["needs_review"] = sorted(set(report["removed_ids"]) - archived.keys())
    report["blocked"] |= bool(report["needs_review"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", default="HEAD")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    reports = []
    for name in FILES:
        previous = subprocess.check_output(["git", "show", args.baseline+":"+name])
        before = json.loads(previous)
        report = compare(before, json.loads(Path(name).read_text()), name)
        if name == FILES[0]:
            check_archives(report, before, Path.cwd(), args.baseline)
        reports.append(report)
    Path(args.output).write_text(json.dumps({"datasets": reports}, indent=2))
    for report in reports:
        print(report["dataset"], "added", report["added"], "removed", report["removed"],
              "BLOCKED" if report["blocked"] else "PASS")
    return int(any(report["blocked"] for report in reports))

if __name__ == "__main__":
    raise SystemExit(main())
