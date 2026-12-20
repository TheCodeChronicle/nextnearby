"""Restore selected committed public datasets to an isolated temporary directory.
Never handles private databases, authentication secrets, or production writes.
"""
import hashlib
import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from publication_guard import FILES, identifiers

EXTRA = ("docs/map/projects.json", "docs/source-health/status.json")

def verify_snapshot(read, destination):
    report = {}
    for name in FILES + EXTRA:
        raw = read(name)
        if not raw:
            raise ValueError("Missing snapshot: " + name)
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as out:
            out.write(raw)
        restored = target.read_bytes()
        if hashlib.sha256(restored).digest() != hashlib.sha256(raw).digest():
            raise ValueError("Restoration checksum mismatch")
        data = json.loads(restored)
        if name in FILES:
            count = len(identifiers(data, name))
        elif name == EXTRA[0]:
            records = data.get("records")
            if not isinstance(records, list) or not records:
                raise ValueError("Invalid map snapshot")
            count = len(records)
        else:
            sources = data.get("sources")
            if not isinstance(sources, list) or not sources:
                raise ValueError("Invalid source snapshot")
            count = len(sources)
        report[name] = {"records": count, "sha256": hashlib.sha256(raw).hexdigest()}
    return report

def main():
    commit = subprocess.check_output(["git","rev-parse","HEAD"], text=True).strip()
    with TemporaryDirectory() as tmp:
        result = verify_snapshot(lambda name: subprocess.check_output(["git","show",commit+":"+name]), Path(tmp))
    print(json.dumps({"commit":commit,"scope":"public datasets only; no production database or credentials restored","restored":result},indent=2))

if __name__ == "__main__":
    main()
