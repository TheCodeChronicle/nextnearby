"""Prepare a validated daily publication in an isolated local checkout.

Never publishes, pushes, or modifies the active website. Review generated files
and publication guard results before a separate, explicitly authorized release.
"""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
TESTS = """test_apex_source_links test_source_records test_source_retry test_source_check_dates test_publication_guard test_source_recovery test_town_agenda_links test_county_permit_summary test_municipal_packets test_moore test_municipal_directory test_harnett test_cumberland_towns test_coverage_audit test_scrape test_public_api test_publish_map test_directory_labels test_premium_home test_premium_explore test_business_categories test_saved test_my_towns test_publish_discovery test_publish_history test_verified_tenants test_business_registry""".split()
STEPS = ["scrape.py", "harnett.py", "rebuild_cached.py", "publish_county_leads.py", "announcement_leads.py", "addressnc.py", "source_health.py", "publish_research.py", "publish_regions.py", "publish_search.py", "publish_map.py", "publish_business_registry.py", "rebuild_cached.py", "publish_saved.py", "publish_discovery.py", "publish_history.py", "publish_seo.py"]

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--staging", type=Path, required=True)
    args = p.parse_args()
    if os.environ.get("NN_INDEPENDENT_COLLECTION") != "enabled":
        raise SystemExit("Independent collection disabled")
    os.umask(0o077)
    stage = args.staging.resolve()
    if stage == ROOT or ROOT in stage.parents or any(x in stage.parts for x in ("public_html", "docs")):
        raise SystemExit("Staging must be private and outside the source tree")
    stage.mkdir(mode=0o700, parents=True, exist_ok=True)
    if stage.stat().st_mode & 0o077:
        raise SystemExit("Staging directory must be private")
    env = {"PATH":os.defpath, "TZ":"America/New_York", "LANG":"C.UTF-8", "NN_PUBLIC_ORIGIN":"https://explorenextnearby.com", "NN_OWNER_ORIGIN":"https://owner.explorenextnearby.com", "GIT_CONFIG_NOSYSTEM":"1", "GIT_CONFIG_GLOBAL":"/dev/null", "GIT_TERMINAL_PROMPT":"0"}
    # Preserve the installed Python executable and Node location without passing runtime secrets.
    env["PATH"] = os.environ.get("PATH", os.defpath)
    def run(cmd, cwd=ROOT, capture=False):
        return subprocess.run(cmd, cwd=cwd, env=env, check=True, text=True, capture_output=capture, timeout=1800).stdout
    if run(["git","status","--porcelain"], capture=True).strip():
        raise SystemExit("Source tree must be clean")
    baseline = run(["git","rev-parse","HEAD"], capture=True).strip()
    lock = stage / "collection.lock"
    fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    work = None
    try:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        work = Path(tempfile.mkdtemp(prefix="candidate-"+stamp+"-", dir=stage))
        run(["git","clone","--no-hardlinks","--no-local","--no-checkout",str(ROOT),str(work)])
        run(["git","checkout","--detach",baseline], work)
        run(["git","remote","remove","origin"], work)
        run([sys.executable,"rebuild_cached.py"], work)
        run([sys.executable,"-m","unittest",*TESTS], work)
        for script in STEPS:
            run([sys.executable,script], work)
        run([sys.executable,"-m","unittest","test_publish_seo"], work)
        run([sys.executable,"verify_publication.py"], work)
        run([sys.executable,"publication_guard.py","--baseline",baseline,"--output","publication-guard.json"], work)
        run([sys.executable,"coverage_audit.py"], work)
        if run(["git","rev-parse","HEAD"], capture=True).strip() != baseline or run(["git","status","--porcelain"], capture=True).strip():
            raise RuntimeError("Source changed; candidate must not be published")
        (work/"candidate-status.json").write_text(json.dumps({"baseline":baseline,"validated_at":stamp,"published":False,"scope":"local candidate; static build and release acceptance still required"},indent=2))
        print("Validated private candidate:", work)
    finally:
        lock.unlink()
        # Failed candidates are retained for private diagnostics, never published.

if __name__ == "__main__":
    main()
