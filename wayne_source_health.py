"""Bounded public source availability checks; never verifies development claims."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, urlopen, HTTPRedirectHandler, build_opener
from urllib.error import HTTPError, URLError

HOSTS = {"www.waynegov.com", "waynegov.com", "www.goldsboronc.gov", "goldsboronc.gov",
         "blog.ncgtpedr.com", "services5.arcgis.com"}

def safe(url):
    u = urlsplit(url)
    return u.scheme == "https" and u.hostname in HOSTS and not u.username and not u.password and u.port in (None, 443)

class SafeRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not safe(newurl):
            raise ValueError("Redirect outside approved source hosts")
        return super().redirect_request(req, fp, code, msg, headers, newurl)

def probe(source, opener=None):
    url = source["url"]
    result = {"id": source["id"], "url": url, "claim_verified": False, "availability": "unavailable"}
    if not safe(url):
        return dict(result, availability="rejected")
    api = source.get("purpose") == "boundary_reference"
    target = url.rstrip("/") + "?f=json" if api else url
    try:
        with (opener or build_opener(SafeRedirect())).open(Request(target, headers={"User-Agent": "NextNearby source health/1.0", "Accept": "application/json" if api else "text/html"}), timeout=12) as response:
            if not safe(response.geturl()):
                return dict(result, availability="rejected")
            result["http_status"] = response.status
            if api:
                raw = response.read(262145)
                if len(raw) > 262144:
                    return dict(result, availability="response_too_large")
                payload = json.loads(raw)
                result["availability"] = "api_metadata_available" if isinstance(payload, dict) and "error" not in payload and isinstance(payload.get("layers"), list) else "invalid_api_response"
            else:
                result["availability"] = "reachable" if "text/html" in response.headers.get("Content-Type", "").lower() else "unexpected_content"
    except HTTPError as error:
        result["http_status"] = error.code
    except (URLError, OSError, ValueError):
        pass
    return result

def report(inventory, check=probe):
    if inventory.get("publication_allowed") is not False:
        raise ValueError("Research boundary violated")
    sources = inventory["sources"]
    if len(sources) > 30 or len({s["id"] for s in sources}) != len(sources):
        raise ValueError("Invalid source inventory")
    return {"checked_at": datetime.now(timezone.utc).isoformat(), "publication_allowed": False,
            "sources": [check(s) for s in sources]}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    output = args.output.resolve()
    if output == root or root in output.parents:
        raise SystemExit("Output must be outside repository")
    data = json.loads((root / "research/wayne-source-inventory.json").read_text())
    result = report(data)
    output.write_text(json.dumps(result, indent=2)+"\n")
    for row in result["sources"]:
        print(row["id"], row["availability"], row.get("http_status", ""))
