"""Verify an existing encrypted NextNearby archive against an independently held digest.

No database connection, production restore, credential rotation or plaintext export.
Preserves the existing offline_recovery archive format.
"""
import argparse
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import stat
from tempfile import TemporaryDirectory

MAX_BYTES = 64 * 1024 * 1024 + 256


def verify_recorded_archive(archive, key, expected_sha256, verifier):
    if not isinstance(expected_sha256, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", expected_sha256):
        raise ValueError("Expected independently recorded SHA-256 digest")
    # Verify exactly the bytes passed to the existing authenticated verifier.
    # Only encrypted bytes are copied; the temporary directory is private.
    with TemporaryDirectory(prefix="nn-recovery-check-") as tmp:
        copy = Path(tmp) / "archive.enc"
        digest = hashlib.sha256()
        total = 0
        with Path(archive).open("rb") as source, copy.open("xb") as target:
            if not stat.S_ISREG(os.fstat(source.fileno()).st_mode):
                raise ValueError("Expected regular archive file")
            os.chmod(copy, 0o600)
            while chunk := source.read(65536):
                total += len(chunk)
                if total > MAX_BYTES:
                    raise ValueError("Archive exceeds size limit")
                digest.update(chunk)
                target.write(chunk)
        if not total or not hmac.compare_digest(digest.hexdigest(), expected_sha256.lower()):
            raise ValueError("Archive checksum mismatch")
        result = verifier(copy, key)
        return {"scope": "EXISTING_ENCRYPTED_APPLICATION_ARCHIVE_ONLY",
                "sha256": digest.hexdigest(), "verified": result,
                "production_restore_verified": False}


def main():
    from offline_recovery import verify, safe_path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("key", type=Path)
    parser.add_argument("expected_sha256", help="Digest from separate trusted recovery records")
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--expanded", action="store_true")
    scope.add_argument("--current", action="store_true")
    args = parser.parse_args()
    try:
        result = verify_recorded_archive(safe_path(args.archive), safe_path(args.key),
                                         args.expected_sha256, lambda source, key: verify(
                                             source,key,expanded=args.expanded,current=args.current))
        print(json.dumps(result, indent=2))
    except Exception:
        raise SystemExit("Recovery verification failed; check local archive, trusted checksum and key.")


if __name__ == "__main__":
    main()
