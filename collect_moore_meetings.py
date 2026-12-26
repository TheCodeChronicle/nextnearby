"""Read-only live discovery of official Moore County meeting documents."""
import argparse
import json
from pathlib import Path
from urllib.request import build_opener, Request, HTTPRedirectHandler
from urllib.error import HTTPError
from moore_meeting_documents import discover

INDEXES = {
    "vass": "https://www.townofvassnc.gov/apps/boards/meetings/all.aspx",
    "foxfire": "https://www.foxfirenc.gov/apps/boards/",
    "whispering-pines": "https://www.vwpnc.org/agendalist.aspx?categoryid=9973",
}
MAX_BYTES = 2 * 1024 * 1024

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def fetch(url):
    if url not in INDEXES.values():
        raise ValueError("Unexpected index")
    opener = build_opener(NoRedirect())
    with opener.open(Request(url, headers={"User-Agent":"NextNearby public meeting document review"}), timeout=12) as response:
        if response.headers.get_content_type() != "text/html":
            raise ValueError("Expected HTML")
        body = response.read(MAX_BYTES+1)
        if len(body)>MAX_BYTES:
            raise ValueError("Response too large")
        return body.decode(response.headers.get_content_charset() or "utf-8", errors="replace")

def collect(get=fetch):
    report = {"publication_allowed":False,"sources":[],"documents":[]}
    for town, url in INDEXES.items():
        item = {"town":town,"index_url":url,"document_count":0}
        report["sources"].append(item)
        try:
            rows = discover(get(url), town, url)
            item.update(status="references_discovered" if rows else "no_matching_references", document_count=len(rows))
            report["documents"].extend(rows)
        except HTTPError as exc:
            item.update(status="restricted" if exc.code in (401,403,429) else "source_error",http_status=exc.code)
            exc.close()
        except (OSError, ValueError, LookupError) as exc:
            item.update(status="source_error",error_type=type(exc).__name__)
    return report

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    root=Path(__file__).resolve().parent
    output=args.output.resolve()
    if output==root or root in output.parents:
        p.error("Review output must be outside repository")
    report=collect()
    output.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report["sources"],indent=2))

if __name__=="__main__":
    main()
