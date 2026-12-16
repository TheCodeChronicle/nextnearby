"""Inspect an authorized local Fayetteville CSV download without publishing rows."""
import argparse
import json
from pathlib import Path
from fayetteville_report_probe import inspect, MAX_BYTES

def inspect_local(path):
    if path.suffix.lower() != ".csv":
        raise ValueError("Select a CSV report")
    with path.open("rb") as f:
        raw = f.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Report exceeds size limit")
    return {"publication_allowed": False, "source_type": "local_authorized_download", **inspect(raw)}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    print(json.dumps(inspect_local(args.report), indent=2))

if __name__ == "__main__":
    main()
