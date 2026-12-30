"""Read-only checks for NextNearby public routing. No credentials or traffic events."""
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPException
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.error import HTTPError
import sys

APEX = "explorenextnearby.com"
BASE = "https://" + APEX
CHECKS = [
    (APEX, "/", None),
    (APEX, "/apex/", None),
    (APEX, "/es/apex/", None),
    (APEX, "/traffic.js", None),
    (APEX, "/sitemap.xml", None),
    (APEX, "/docs/", "/"),
    (APEX, "/docs/apex/", "/apex/"),
    (APEX, "/docs/sitemap.xml", "/sitemap.xml"),
    ("www." + APEX, "/", "/"),
    ("www." + APEX, "/apex/?ref=route-check", "/apex/?ref=route-check"),
]


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def check(item):
    host, path, target = item
    req = Request("https://" + host + path, headers={"Cache-Control": "no-cache"})
    try:
        try:
            response = build_opener(NoRedirect).open(req, timeout=12)
        except HTTPError as error:
            response = error
        with response:
            if target is None:
                ok = response.status == 200
            else:
                ok = response.status in (301, 308) and response.headers.get("Location") == BASE + target
            return host + path, response.status, ok
    except (OSError, ValueError, HTTPException):
        return host + path, "unavailable", False


if __name__ == "__main__":
    with ThreadPoolExecutor(3) as pool:
        results = list(pool.map(check,CHECKS))
    for name,status,ok in results:
        print("PASS" if ok else "REVIEW",status,name)
    sys.exit(int(not all(row[2] for row in results)))
