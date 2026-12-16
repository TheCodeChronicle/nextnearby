"""Authenticated archives for local test databases. Keep the key separate and offline."""
import argparse
import os
from pathlib import Path
import stat
from tempfile import TemporaryDirectory

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from commercial_backup import safe_path, copy_new, inspect

MAGIC = b"NextNearby-DB-test-v1\0"
LIMIT = 64 * 1024 * 1024


def create(path, data):
    path = safe_path(path)
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    try:
        with os.fdopen(fd, "wb") as file:
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
    except BaseException:
        path.unlink(missing_ok=True)
        raise


def generate_key(path):
    create(path, AESGCM.generate_key(bit_length=256))


def cipher(path):
    path = safe_path(path)
    info = path.stat()
    if (not stat.S_ISREG(info.st_mode) or info.st_size != 32 or info.st_mode & 0o077
            or info.st_uid != os.getuid() or info.st_nlink != 1):
        raise ValueError("Expected a private 32-byte key file")
    return AESGCM(path.read_bytes())


def archive(source, destination, key):
    aes = cipher(key)
    with TemporaryDirectory() as tmp:
        snapshot = Path(tmp)/"snapshot.db"
        counts = copy_new(source,snapshot)
        if snapshot.stat().st_size > LIMIT:
            raise ValueError("Local archive size limit exceeded")
        nonce = os.urandom(12)
        sealed = aes.encrypt(nonce,snapshot.read_bytes(),MAGIC)
        create(destination,MAGIC + nonce + sealed)
        return counts


def recover(source, key, destination=None):
    source = safe_path(source)
    if not source.is_file() or source.stat().st_size > LIMIT + len(MAGIC) + 28:
        raise ValueError("Invalid archive size")
    raw = source.read_bytes()
    if not raw.startswith(MAGIC) or len(raw) <= len(MAGIC)+28:
        raise ValueError("Expected an encrypted NextNearby archive")
    offset = len(MAGIC)
    try:
        data = cipher(key).decrypt(raw[offset:offset+12],raw[offset+12:],MAGIC)
    except InvalidTag:
        raise ValueError("Wrong key or damaged archive") from None
    with TemporaryDirectory() as tmp:
        snapshot = Path(tmp)/"verified.db"
        create(snapshot,data)
        counts = inspect(snapshot)
        if destination is not None:
            target = safe_path(destination)
            for suffix in (".factors","-wal","-shm","-journal"):
                if os.path.lexists(str(target)+suffix):
                    raise FileExistsError("Use a fresh database name without associated files")
            copy_new(snapshot,target)
        return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action",required=True)
    for action in ("keygen","archive","verify","restore"):
        sub = commands.add_parser(action)
        sub.add_argument("--key",required=True)
        if action != "keygen":
            sub.add_argument("source")
        if action in ("archive","restore"):
            sub.add_argument("destination")
    args = parser.parse_args()
    if args.action == "keygen":
        generate_key(args.key)
    elif args.action == "archive":
        print(archive(args.source,args.destination,args.key))
    else:
        print(recover(args.source,args.key,getattr(args,"destination",None)))
