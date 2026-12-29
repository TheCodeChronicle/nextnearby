"""Send a verified research archive to the private store using a short-lived GitHub OIDC token.

No stored credential. The receiver must verify the token, hash the exact request body,
store idempotently and answer with the digest it read back from the database.
"""
import argparse
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from wayne_research_archive import MAX_BYTES, canonical, verify

AUDIENCE = "nextnearby-research-sync"
RETRY_STATUS = {429, 500, 502, 503, 504}


class SyncError(Exception):
    pass


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def send(request):
    """Open a request without following redirects, so tokens cannot be forwarded."""
    with urllib.request.build_opener(NoRedirect).open(request, timeout=30) as response:
        return response.read(65536)


def require_https(url):
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https" or not parts.hostname or parts.username:
        raise SyncError("Sync endpoints must be plain HTTPS URLs")
    return url


def oidc_token(env, opener=send):
    url = env.get("ACTIONS_ID_TOKEN_REQUEST_URL")
    bearer = env.get("ACTIONS_ID_TOKEN_REQUEST_TOKEN")
    if not url or not bearer:
        raise SyncError("OIDC unavailable: the job needs id-token: write")
    url = require_https(url) + ("&" if "?" in url else "?") + urllib.parse.urlencode({"audience": AUDIENCE})
    request = urllib.request.Request(url, headers={"Authorization": "Bearer " + bearer})
    return json.loads(opener(request))["value"]


def sync(archive, endpoint, token, opener=send, attempts=4, sleep=time.sleep):
    verify(archive)
    require_https(endpoint)
    body = canonical(archive["payload"])
    headers = {
        "Authorization": "Bearer " + token,
        "Content-Type": "application/json",
        "X-Archive-SHA256": archive["sha256"],
    }
    for attempt in range(1, attempts + 1):
        try:
            raw = opener(urllib.request.Request(endpoint, data=body, headers=headers, method="POST"))
            break
        except urllib.error.HTTPError as error:
            if error.code not in RETRY_STATUS or attempt == attempts:
                raise SyncError(f"Receiver returned HTTP {error.code}") from None
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if attempt == attempts:
                raise SyncError("Receiver unreachable") from None
        sleep(2 ** attempt)
    try:
        result = json.loads(raw)
        ok = (result["sha256"] == archive["sha256"] and result["bytes"] == archive["bytes"]
              and result["status"] in ("stored", "duplicate"))
    except (ValueError, KeyError, TypeError):
        ok = False
    if not ok:
        raise SyncError("Database readback did not match the archive")
    return result["status"]


def sync_credentials(env, endpoint):
    mode = env.get("NN_WAYNE_AUTH_MODE", "github")
    if mode == "github":
        return oidc_token(env)
    if mode != "independent":
        raise SyncError("Unsupported authentication mode")
    if env.get("NN_INDEPENDENT_WAYNE_SYNC") != "enabled":
        raise SyncError("Independent synchronization disabled")
    if endpoint != "https://owner.explorenextnearby.com/research-sync/wayne":
        raise SyncError("Independent sync requires approved owner endpoint")
    key = env.get("NN_WAYNE_SYNC_KEY", "")
    if not re.fullmatch(r"[a-f0-9]{64}", key):
        raise SyncError("Dedicated synchronization credential unavailable")
    return key


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    args = parser.parse_args()
    endpoint = os.environ.get("NN_SYNC_URL", "")
    try:
        if not endpoint:
            raise SyncError("NN_SYNC_URL is not configured")
        if args.archive.stat().st_size > MAX_BYTES + 1000:
            raise SyncError("Archive too large")
        archive = json.loads(args.archive.read_text(encoding="utf-8"))
        status = sync(archive, endpoint, sync_credentials(os.environ, endpoint))
    except (SyncError, ValueError, KeyError, OSError) as error:
        raise SystemExit(f"Research sync failed: {error}")
    print("Research sync:", status, archive["sha256"])


if __name__ == "__main__":
    main()
