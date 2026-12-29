"""Create and verify a local Git history backup without a remote connection."""
import argparse
from datetime import datetime, timezone
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]

def git(*args, cwd=ROOT):
    return subprocess.check_output(["git", *args], cwd=cwd, stderr=subprocess.PIPE, text=True).strip()

def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--destination", required=True, type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    dest = args.destination.resolve()
    if dest == ROOT or ROOT in dest.parents or "public_html" in dest.parts or "docs" in dest.parts:
        raise SystemExit("Choose private backup storage outside the source tree and web root")
    dest.mkdir(mode=0o700, parents=True, exist_ok=True)
    if dest.stat().st_mode & 0o077:
        raise SystemExit("Backup directory must be private (0700)")
    if git("status", "--porcelain"):
        raise SystemExit("Commit or separately archive outstanding source changes before backup")
    if git("rev-parse", "--is-shallow-repository") != "false":
        raise SystemExit("Complete history is required, not a shallow checkout")
    head = git("rev-parse", "HEAD")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    with tempfile.TemporaryDirectory(dir=dest) as temp:
        tmp = Path(temp)
        bundle = tmp / "source.bundle"
        git("bundle", "create", str(bundle), "--all")
        git("bundle", "verify", str(bundle))
        clone = tmp / "restore"
        git("clone", "--no-hardlinks", str(bundle), str(clone))
        git("cat-file", "-e", head + "^{commit}", cwd=clone)
        git("checkout", "--detach", head, cwd=clone)
        if git("rev-parse", "HEAD", cwd=clone) != head:
            raise RuntimeError("Restore mismatch")
        git("fsck", "--full", cwd=clone)
        checksum = digest(bundle)
        target = dest / ("nextnearby-" + stamp + ".bundle")
        os.replace(bundle, target)
        manifest = dest / (target.name + ".sha256")
        manifest.write_text(checksum + "  " + target.name + "\n", encoding="utf-8")
        print("Source history restored locally and checksum recorded:", target.name)
        print("This does not back up database records, runtime secrets, untracked files or external assets.")
        print("Encrypt and copy to separate trusted storage before infrastructure retirement.")

if __name__ == "__main__":
    main()
