"""Inventory research sources for manual availability review, without fetching or publishing."""
import argparse
import json
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlsplit
from research_queue import build, valid_source

def inventory(queue):
    sources = defaultdict(list)
    for row in queue["records"]:
        url = row.get("source")
        if valid_source(url):
            sources[url].append(row["id"])
    return {"publication_allowed": False, "unique_sources": len(sources),
            "sources": [{"url": url, "host": urlsplit(url).hostname,
                         "record_ids": sorted(ids), "availability": "not_checked",
                         "claim_verified": False}
                        for url, ids in sorted(sources.items())]}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    root = Path(__file__).resolve().parent
    output = args.output.resolve()
    if output == root or root in output.parents:
        raise SystemExit("Output must be outside repository")
    queue = build(root)
    if queue["errors"]:
        raise SystemExit("Research input errors")
    report = inventory(queue)
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("Unique source URLs:", report["unique_sources"])

if __name__ == "__main__":
    main()
