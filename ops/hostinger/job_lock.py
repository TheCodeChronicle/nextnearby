"""Linux private runner locks. Leave a stable inode across restarts."""
from contextlib import contextmanager
import fcntl
import os
import tempfile

MARKER = b"NextNearby flock v1\n"


@contextmanager
def job_lock(path):
    # Publish an initialized file atomically. Never adopt an older runner's empty lock.
    if not path.exists():
        with tempfile.NamedTemporaryFile(dir=path.parent) as pending:
            pending.write(MARKER)
            pending.flush()
            try:
                os.link(pending.name, path)
            except FileExistsError:
                pass
    with open(path, 'rb', opener=lambda name, flags: os.open(name, flags | os.O_NOFOLLOW)) as lock:
        if lock.read(len(MARKER) + 1) != MARKER:
            raise SystemExit("Legacy or unknown lock. Verify prior job has stopped before migration.")
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit("Job already running") from None
        # Keep the lock until a running worker exits even if its parent is killed.
        yield lock.fileno()
