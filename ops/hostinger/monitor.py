"""Independent read-only monitoring; report directory must be private."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]

def run_health(run, output, destination):
    """Keep the diagnostic report even when the probe exits with an alarm."""
    try:
        run([sys.executable, "production_health.py", "--output", str(output)])
    except subprocess.CalledProcessError:
        if output.is_file():
            data = json.loads(output.read_text())
            if data.get("summary", {}).get("public_service_status") == "failed" and data.get("automatic_writes") is False:
                os.replace(output, destination)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job", choices=["health", "sources", "municipal", "autocare", "recovery"])
    parser.add_argument("--reports", required=True, type=Path)
    args = parser.parse_args()
    if os.environ.get("NN_INDEPENDENT_MONITORING") != "enabled":
        raise SystemExit("Independent monitoring disabled")
    if os.environ.get("NN_PUBLIC_ORIGIN") != "https://explorenextnearby.com" or os.environ.get("NN_OWNER_ORIGIN") != "https://owner.explorenextnearby.com":
        raise SystemExit("New deployment origins required")
    os.umask(0o077)
    reports = args.reports.resolve()
    if ROOT == reports or ROOT in reports.parents or "public_html" in reports.parts or "docs" in reports.parts:
        raise SystemExit("Use a private report directory outside the release tree")
    reports.mkdir(mode=0o700, parents=True, exist_ok=True)
    if reports.stat().st_mode & 0o077:
        raise SystemExit("Report directory must be private (0700)")
    env = {k:v for k,v in os.environ.items() if not k.startswith("NN_") or k in ("NN_PUBLIC_ORIGIN", "NN_OWNER_ORIGIN")}
    for k in ("REPORT_KEY", "STRIPE_TEST_SECRET", "GITHUB_TOKEN", "GH_TOKEN", "DATABASE_URL"):
        env.pop(k, None)
    def run(cmd):
        return subprocess.run(cmd, cwd=ROOT, env=env, check=True, capture_output=True, text=True, timeout=600).stdout
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    lock = reports / (args.job + ".lock")
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        raise SystemExit("Job already locked; investigate interrupted run before clearing")
    os.close(fd)
    try:
        with tempfile.TemporaryDirectory(dir=reports) as tmp:
            tmp = Path(tmp)
            output = tmp / "report.json"
            if args.job == "health":
                run_health(run, output, reports / ("health-" + stamp + ".json"))
            elif args.job == "sources":
                state = tmp / "state.json"
                previous = reports / "source-state.json"
                cmd = [sys.executable, "research_source_monitor.py", "--limit", "20", "--output", str(output), "--state-output", str(state)]
                if previous.is_file():
                    cmd += ["--previous", str(previous)]
                run(cmd)
                data = json.loads(output.read_text())
                observation = json.loads(state.read_text())
                if data["publication_allowed"] is not False or data["requests_attempted"] > 20 or not all(r["claim_verified"] is False for r in data["sources"]):
                    raise ValueError("Source safeguards failed")
                if observation["publication_allowed"] is not False or not all(e["claim_verified"] is False for e in observation["events"]):
                    raise ValueError("Observation safeguards failed")
                os.replace(state, previous)
            elif args.job == "municipal":
                result = json.loads(run([sys.executable, "run_municipal_sync.py"]))
                if result["mode"] != "dry-run" or result["publication_allowed"] is not False or result["candidates"] <= 0 or "confirmed" in result:
                    raise ValueError("Dry-run safeguards failed")
                output.write_text(json.dumps(result))
            else:
                command = ["node", "tools/autocare_readonly.mjs"] if args.job == "autocare" else [sys.executable, "recovery_drill.py"]
                output.write_text(json.dumps({"completed": True, "output": run(command)}))
            json.loads(output.read_text())
            os.replace(output, reports / (args.job + "-" + stamp + ".json"))
        print(stamp, args.job, "completed")
    finally:
        lock.unlink()

if __name__ == "__main__":
    main()
