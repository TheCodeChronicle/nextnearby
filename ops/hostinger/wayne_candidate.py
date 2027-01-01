"""Independent Wayne County evidence collection; private review only."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--reports", required=True, type=Path)
    p.add_argument("--previous", type=Path, help="Previously verified research directory")
    args = p.parse_args()
    if os.environ.get("NN_INDEPENDENT_WAYNE") != "enabled":
        raise SystemExit("Independent Wayne research disabled")
    os.umask(0o077)
    reports = args.reports.resolve()
    if reports == ROOT or ROOT in reports.parents or any(x in reports.parts for x in ("public_html","docs")):
        raise SystemExit("Use private report storage")
    reports.mkdir(mode=0o700, parents=True, exist_ok=True)
    if reports.stat().st_mode & 0o077:
        raise SystemExit("Report storage must be private")
    if not shutil.which("pdftotext"):
        raise SystemExit("Poppler pdftotext is required")
    env = {"PATH":os.environ.get("PATH",os.defpath),"LANG":"C.UTF-8","TZ":"America/New_York"}
    def run(*args):
        subprocess.run([sys.executable,*map(str,args)],pass_fds=(fd,),cwd=ROOT,env=env,check=True,timeout=600)
    lock = reports / "wayne.lock"
    if __package__:
        from .job_lock import job_lock
    else:
        from job_lock import job_lock
    with job_lock(lock) as fd:
        prior = args.previous.resolve() if args.previous else None
        marker = reports / "latest.json"
        if prior is None and marker.exists():
            name = json.loads(marker.read_text())["directory"]
            if Path(name).name != name or not name.startswith("wayne-"):
                raise ValueError("Invalid previous snapshot reference")
            prior = reports / name
        with tempfile.TemporaryDirectory(dir=reports) as tmp:
            work=Path(tmp)
            watch=work/"wayne-document-watch.json"
            review=work/"wayne-document-review.json"
            matches=work/"wayne-evidence-match.json"
            archive=work/"wayne-research-archive.json"
            def previous(name):
                if prior is None:
                    return []
                path=prior/name
                if not path.is_file():
                    raise ValueError("Previous evidence missing: "+name)
                json.loads(path.read_text())
                return ["--previous",path]
            run("-m","unittest","-v","test_wayne_document_watch","test_wayne_document_review","test_wayne_evidence_match","test_wayne_research_archive","test_wayne_research_sync")
            run("wayne_document_watch.py","--output",watch,*previous(watch.name))
            run("wayne_document_review.py","--snapshot",watch,"--output",review,*previous(review.name))
            run("wayne_evidence_match.py","--review",review,"--output",matches)
            run("wayne_research_archive.py","--report",matches,"--output",archive)
            for f in (watch,review,matches,archive):
                json.loads(f.read_text())
            shutil.copyfile(ROOT/"tools/research-review.html",work/"wayne-review-desk.html")
            stamp=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
            name="wayne-"+stamp
            target=reports/name
            target.mkdir(mode=0o700)
            for f in work.iterdir():
                os.replace(f,target/f.name)
            pending=reports/".latest.tmp"
            pending.write_text(json.dumps({"directory":name,"publication_allowed":False,"cloud_sync":False,"previous_snapshot_used":prior is not None}))
            os.replace(pending,marker)
            print("Private evidence archive prepared:",name)
            print("No public publication or cloud synchronization performed.")

if __name__=="__main__":
    main()
