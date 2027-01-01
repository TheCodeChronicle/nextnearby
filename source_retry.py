"""Bounded retries for temporary public-source failures."""
import time
from urllib.error import HTTPError, URLError

def retry_source(fetch, today, sleep=time.sleep):
    for attempt in range(1, 4):
        try:
            return fetch(today), attempt
        except HTTPError as exc:
            # Respect access restrictions and rate limits; do not retry these.
            if (exc.headers and exc.headers.get("Retry-After")) or exc.code not in (408, 500, 502, 503, 504) or attempt == 3:
                raise
        except (TimeoutError, ConnectionError, URLError):
            if attempt == 3:
                raise
        sleep(2 ** attempt)
