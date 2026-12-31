"""Single-host cron coordinator. Run privately every 15 minutes after cutover."""
import datetime as dt
import fcntl
import hashlib
import os
from pathlib import Path
import subprocess
import sys
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
EAST = ZoneInfo("America/New_York")
JOBS = {3:"municipal", 4:"maintenance", 5:"google", 6:"backup"}


def private(folder):
    path = Path(folder).resolve(strict=True)
    if not path.is_dir() or any(x in path.parts for x in ("docs","public_html")) or path.stat().st_mode & 0o077 or path.stat().st_uid != os.getuid():
        raise ValueError("An owner-only folder outside the site is required")
    return path


def verify(folder, now):
    folder = private(folder)
    files = sorted(folder.glob("nextnearby-*.bundle"))
    if not files:
        raise ValueError("Source backup missing")
    bundle = files[-1]
    manifest = bundle.with_name(bundle.name+".sha256")
    if bundle.is_symlink() or manifest.is_symlink() or not 0 <= now.timestamp()-bundle.stat().st_mtime <= 36*3600:
        raise ValueError("Source backup stale or invalid")
    with bundle.open("rb") as stream:
        digest = hashlib.file_digest(stream,"sha256").hexdigest()
    if manifest.read_text().split() != [digest,bundle.name]:
        raise ValueError("Source checksum mismatch")
    subprocess.run(["git","bundle","list-heads",str(bundle)],check=True,stdout=subprocess.DEVNULL,timeout=60)


def execute(job, now):
    if job=="backup":
        verify(os.environ["NN_SOURCE_BACKUPS"],now)
        return
    subprocess.run(["node",str(HERE/"schedule.mjs"),job],timeout=145,check=True)


def tick(folder, now, run=execute, *, hourly=False):
    folder = private(folder)
    local = now.astimezone(EAST)
    job = JOBS.get(local.hour)
    # The normal 04:00 run covers that hour. Use a separate slot for other hours.
    extra = hourly and job != "maintenance" and (not job or 15 <= local.minute < 45)
    if extra:
        job = "maintenance"
    if not job:
        return "idle"
    with (folder/"schedule.lock").open("a") as lock:
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            return "busy"
        marker=folder/f"{local.date()}-{job}"
        if extra:
            marker = folder / f"{int(now.timestamp()) // 3600}-maintenance-hour"
        if marker.exists():
            if marker.read_text().startswith("ok "):
                return "already completed"
            raise RuntimeError("Unconfirmed previous attempt. Check the owner report before retrying.")
        with marker.open("x") as stream:
            stream.write("started "+now.isoformat())
            stream.flush()
            os.fsync(stream.fileno())
        try:
            run(job,now)
        except Exception:
            marker.write_text("unconfirmed "+now.isoformat())
            raise RuntimeError(job+" unconfirmed. Check private job logs.") from None
        marker.write_text("ok "+now.isoformat())
        return job+" completed"


if __name__=="__main__":
    os.umask(0o077)
    if os.getenv("NN_INDEPENDENT_SCHEDULER")!="enabled":
        sys.exit("Scheduling disabled")
    print(tick(os.environ["NN_JOB_STATE"],dt.datetime.now(dt.timezone.utc),
               hourly=os.getenv("NN_AUTOCARE_SCHEDULER")=="enabled"))
