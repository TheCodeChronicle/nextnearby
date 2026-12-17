"""Carrboro (Orange County): the town's Active Developments layer (public ArcGIS MapServer, layer 10).
CRMZ = type code (C commercial, R residential, M mixed use, Z rezoning); CRMZStatus = P pending / A approved."""
import re
import urllib.parse

import devmap
import hollymap

LAYER = "https://gis.carrboronc.gov/server/rest/services/SP/CurrentDevelopmentsSP/MapServer/10"
TYPES = {"C": ("business", "Commercial"), "R": ("homes", "Homes"), "M": ("business", "Mixed use"), "Z": ("other", "Rezoning")}
STATUSES = {"P": "Proposed", "A": "Approved"}


PARCEL_LAYER = "https://services.gis.nc.gov/secure/rest/services/NC1Map_Parcels/MapServer/0"


def parcel_points(features, fetch):
    """Use one official point only when every listed PIN has a unique county match."""
    requests = {}
    for f in features:
        a = f["attributes"]
        raw = a.get("PIN_1") or ""
        if a.get("InReport") == 0 or not re.fullmatch(r"[0-9]{10}(?:, *[0-9]{10})*", raw):
            continue
        requests[a["OBJECTID"]] = raw.replace(" ", "").split(",")
    pins = sorted({pin for group in requests.values() for pin in group})
    if not pins or len(pins) > 100:
        return {}
    clause = ",".join("'"+pin+"'" for pin in pins)
    q = urllib.parse.urlencode(dict(where="cntyname='Orange' AND parno IN ("+clause+")",
                                  outFields="cntyname,parno", returnGeometry="true", outSR=4326,f="json"))
    result = fetch(PARCEL_LAYER+"/query?"+q)
    if result.get("exceededTransferLimit") or result.get("spatialReference",{}).get("wkid") != 4326:
        return {}
    by_pin = {}
    for row in result["features"]:
        a = row["attributes"]
        pin = a.get("parno")
        if a.get("cntyname") != "Orange" or pin not in pins:
            continue
        geometry = row.get("geometry") or {}
        lon, lat = geometry.get("x"), geometry.get("y")
        if pin in by_pin or not lat or not lon or not (35.8 < lat < 36.1 and -79.3 < lon < -79):
            by_pin[pin] = None
        else:
            by_pin[pin] = (lat,lon)
    return {oid:by_pin[group[0]] for oid,group in requests.items() if all(by_pin.get(k) for k in group)}


def fetch_projects(fetch_fn=devmap.fetch_json):
    q = urllib.parse.urlencode({"where": "1=1", "outFields": "*", "returnGeometry": "true", "outSR": "4326", "f": "json"})
    data = fetch_fn(f"{LAYER}/query?{q}")
    if "features" not in data:
        raise RuntimeError(f"carrboro layer: unexpected response {str(data)[:160]}")
    c, out = hollymap.clean, []
    try:
        pins = parcel_points(data["features"], fetch_fn)
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as exc:
        print("Carrboro parcel supplement unavailable",type(exc).__name__)
        pins = {}
    for f in data["features"]:
        a = f["attributes"]
        name = c(a.get("DevelopmentName"))
        status = STATUSES.get((c(a.get("CRMZStatus")) or "").upper())
        if not name or not status or a.get("InReport") == 0:
            continue
        group, kind = TYPES.get((c(a.get("CRMZ")) or "").upper()) or hollymap.classify(c(a.get("ProjDesc")), name)
        desc = c(a.get("ProjDesc"))
        if group == "other" and desc:  # a rezoning request: say what it is for
            g2, _ = hollymap.classify(desc, name)
            group = g2 if g2 in ("homes", "business") else group
        lat, lon = hollymap.center(f.get("geometry"))
        extra = {}
        if lat is None and a.get("OBJECTID") in pins:
            lat, lon = pins[a["OBJECTID"]]
            extra = {"coordinate_source":PARCEL_LAYER, "coordinate_scope":"First listed parcel center"}
        units = re.search(r"(\d[\d,]*)\s*(?:residential\s*)?(?:units|lots|homes|dwelling)", desc or "", re.I)
        out.append({**extra, "key": f"oid:{a.get('OBJECTID')}", "id": a.get("OBJECTID"), "name": name, "number": c(a.get("EnergovID")),
                    "link": c(a.get("URL")), "link_label": "Town project record", "type": kind, "group": group, "kind": kind,
                    "status": status, "description": desc,
                    "lots": int(units.group(1).replace(",", "")) if units and group == "homes" else None,
                    "mf_units": None, "non_res_sq_ft": None, "lat": lat, "lon": lon, "master_plan": None,
                    "dates": {"proposed": None, "approved": None, "construction_start": None, "completed": None},
                    "hearing_date": None})
    return out
