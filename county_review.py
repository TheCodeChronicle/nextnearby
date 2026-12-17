"""Compare the catalog to NCDOT county fields without changing assignments."""
from collections import defaultdict, Counter
from pathlib import Path
from urllib.parse import urlencode
import json
import re
from devmap import fetch_json

SOURCE = "https://gis11.services.ncdot.gov/arcgis/rest/services/NCDOT_CityBdy_Poly/MapServer/0"
FIELDS = ["CountyName"+str(n) for n in range(1,5)]


def normalized(name):
    return re.sub("[^a-z0-9]", "", name.casefold()).replace("saintpauls","stpauls")


def compare(catalog, lookup):
    rows = []
    for pid, place in sorted(catalog["places"].items()):
        found = sorted(lookup.get(normalized(place["name"]),set()))
        expected = sorted(place["counties"])
        status = ("Community" if place["type"]!="municipality" else "Missing" if not found
                  else "Match" if found==expected else "Compare")
        rows.append([pid, place["name"], ", ".join(expected), ", ".join(found) or "—",status])
    return rows


def inspect(fetch=fetch_json):
    meta = fetch(SOURCE+"?f=json")
    codes = {x["code"]:x["name"] for x in next(f for f in meta["fields"] if f["name"]=="CountyName1")["domain"]["codedValues"]}
    data = fetch(SOURCE+"/query?"+urlencode(dict(where="ToDate IS NULL",
        outFields="MunicipalBoundaryName,"+",".join(FIELDS),returnGeometry="false",f="json")))
    if not data.get("features") or data.get("exceededTransferLimit"):
        raise ValueError("Missing or truncated NCDOT records")
    lookup = defaultdict(set)
    for item in data["features"]:
        row = item["attributes"]
        for field in FIELDS:
            raw = row[field]
            value = str(codes.get(raw,raw) or "").strip().title()
            if value:
                lookup[normalized(row["MunicipalBoundaryName"])].add(value)
    return compare(json.loads(Path("regions.json").read_text()),lookup)


def report(rows, day):
    print("# County membership review\n")
    print(f"Checked {day} against [NCDOT municipal boundaries]({SOURCE}).")
    print("Compare indicates a disagreement requiring manual review. Unincorporated communities are outside this layer. County fields alone do not establish jurisdiction for a parcel.\n")
    print(" · ".join(f"{k} {v}" for k,v in Counter(r[-1] for r in rows).items()))
    print("\n| ID | Place | Catalog counties | NCDOT counties | Result |\n|---|---|---|---|---|")
    for row in rows:
        print("| "+" | ".join(x.replace("|","/") for x in row)+" |")


if __name__ == "__main__":
    from datetime import date
    report(inspect(),date.today())
