"""Paged, retry-limited reader for public ArcGIS layers. Read-only."""
import time
from urllib.parse import urlencode
from devmap import fetch_json


def fetch_layer(url, fetch=fetch_json, page=1000, max_pages=20, retries=3, pause=1.0):
    rows, seen = [], set()
    for number in range(max_pages):
        query = url + "/query?" + urlencode(dict(where="1=1", outFields="*", f="json",
            resultOffset=len(rows), resultRecordCount=page, returnGeometry="false"))
        for attempt in range(retries):
            try:
                data = fetch(query)
                if "error" in data or not isinstance(data.get("features"), list):
                    raise ValueError("Bad ArcGIS response")
                break
            except Exception:
                if attempt == retries - 1:
                    raise
                time.sleep(pause * (attempt + 1))
        batch = [f["attributes"] for f in data["features"]]
        key = repr(batch[:1])
        if batch and key in seen:
            raise ValueError("Server ignored pagination")
        seen.add(key)
        rows.extend(batch)
        if not data.get("exceededTransferLimit"):
            return rows
        if not batch:
            raise ValueError("Truncated with empty page")
        time.sleep(pause)
    raise ValueError("Page limit reached")
