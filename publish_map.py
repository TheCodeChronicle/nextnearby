"""Publish a map of existing municipal development records with reported coordinates."""
import json
import source_records
from verified_tenants import tenants
import publish_business_registry as directory
import math
import re
import hashlib
from datetime import datetime
from zoneinfo import ZoneInfo
from opening_reviews import load_reviews, load_reports, publication
from pathlib import Path
import render
from business_evidence import opening_label
from business_categories import CATEGORIES, tags, listing_tags
from publish_regions import page

ROOT = Path(__file__).resolve().parent

def coordinates(p):
    try:
        if isinstance(p.get("lat"), bool) or isinstance(p.get("lon"), bool):
            return None
        lat, lon = float(p["lat"]), float(p["lon"])
    except (KeyError, TypeError, ValueError, OverflowError):
        return None
    # Broad NC envelope for rejecting obvious bad coordinates, not a boundary test.
    if not (math.isfinite(lat) and math.isfinite(lon) and 33.7 <= lat <= 36.7 and -84.5 <= lon <= -75.3):
        return None
    return [lat, lon]

def business_point(business, today):
    point = business.get("coordinates")
    if point is None:
        return None
    if not business.get("coordinate_source") or not business.get("location_checked"):
        raise ValueError("Missing location evidence")
    if datetime.fromisoformat(business["location_checked"]).date() > today:
        return None
    if not isinstance(point,list) or len(point)!=2 or any(type(x) not in (float,int) for x in point) or not coordinates(dict(lat=point[0],lon=point[1])):
        raise ValueError("Invalid business point")
    return point


def collect(root):
    rows, skipped = [], 0
    today=datetime.now(ZoneInfo('America/New_York')).date()
    reviews,reports=load_reviews(root),load_reports(root)
    extra = directory.project_listings(root,today)
    slugs, places = {}, {}
    for path in sorted((root / "towns").glob("*.json")):
        town = json.loads(path.read_text())
        slug = town["slug"]
        source = root / "data" / slug / "projects.json"
        if not source.is_file() or not (root / "docs" / slug / "index.html").is_file():
            continue
        slugs[town["name"]] = slug
        places[town["name"]] = dict(slug=slug,unmapped=0)
        for key, p in json.loads(source.read_text()).items():
            group = render.project_group(p)
            if not p.get("name") or group not in {"business", "homes", "other"}:
                continue
            point = coordinates(p)
            business = extra.get((town["name"], key))
            if point is None and business and not business.get("site"):
                point = business_point(business, today)
            if point is None:
                skipped += 1
                places[town["name"]]["unmapped"] += 1
                continue
            rows.append(dict(name=p["name"], town=town["name"], slug=slug, group=group,
                             stage=render.effective_status(p) or "unknown",
                             opening=opening_label(p) if group == "business" else "",
                             coordinates=point))
            if group == "business":
                rows[-1]["business_categories"] = tags(p, group)
            # Separate applications can share a site and title. Show their
            # public case references without combining records or statuses.
            number = p.get("number")
            if isinstance(number, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]{1,47}", number):
                rows[-1]["case_number"] = number
            if p.get("township"):
                rows[-1]["township"]=p["township"]
            identity=hashlib.sha256((slug+"\\0"+str(key)).encode()).hexdigest()[:32]
            rows[-1]["id"]=identity
            names = tenants(town["name"], p, today, root)
            if business:
                names.append(business)
            if names:
                rows[-1]["businesses"] = names
            record_url = source_records.public_url(town["name"],p)
            if isinstance(record_url,str) and record_url.startswith("https://"):
                rows[-1]["record_source"] = record_url
            if source_records.reversed_dates(p,render.PLACEHOLDER_DATE):
                rows[-1]["date_conflict"] = True
            rows[-1].update(publication(reviews,reports,rows[-1],p,today))
    sites = {}
    if (root/"independent_businesses.json").exists():
        linked = {b["id"] for r in rows for b in r.get("businesses",[])}
        for b in directory.collect(root,today):
            if b["id"] in linked or b.get("application") or b["town"] not in slugs:
                continue
            point = business_point(b,today)
            if point is None:
                continue
            name = b.get("site",b["name"])
            site = sites.setdefault((b["town"],name,tuple(point)),dict(
                name=name,town=b["town"],slug=slugs[b["town"]],group="business",
                stage="Shared site" if b.get("site") else b["label"],
                coordinates=point,businesses=[],directory_only=True))
            site["businesses"].append(b)
    by_listing = {}
    for site in [*rows, *sites.values()]:
        for listing in site.get("businesses", []):
            by_listing[listing["id"]] = listing_tags(listing)
    return {"categories":CATEGORIES,"listing_categories":by_listing,"places":places,"records":rows,"missing_or_invalid_coordinates":skipped,"business_locations":list(sites.values())}

def generate(root=ROOT):
    folder = root / "docs" / "map"
    folder.mkdir(parents=True, exist_ok=True)
    data = collect(root)
    (folder / "projects.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    body = """<p><a href="../business-verification/">New &amp; Upcoming Businesses</a> lists the sources for business locations. Locations may represent a shared development or an approximate business address. Map pins may be approximate; a completed development does not establish a business opening.</p>
<style>#development-map{position:relative;overflow:hidden;height:clamp(300px,45vh,550px);border-radius:16px;background:#e6eef3;margin:12px 0;isolation:isolate}#development-map .leaflet-tile{max-width:none!important;max-height:none!important}select,button{font:inherit;min-height:44px}#map-list{max-height:360px;overflow:auto}#map-list button{margin:3px 0;cursor:pointer} .map-controls{display:flex;gap:12px;flex-wrap:wrap;align-items:end}.map-controls label{display:block;font-weight:600}</style>
<div class="map-controls"><div><label for="map-town">Town</label><select id="map-town"><option value="">All locations</option></select></div><div><label for="map-category">Category</label><select id="map-category"><option value="">All categories</option><option value="business">Business</option><option value="homes">Housing</option><option value="other">Other</option></select></div><div><label for="map-stage">Status</label><select id="map-stage"><option value="">All statuses</option></select></div><button id="map-fit" type="button">Fit results</button></div>
<label for="map-query">Search projects</label><input id="map-query" type="search" placeholder="Business, project or town">
<details id="map-extra-filters" open><summary>More map filters</summary><div class="map-personal"><label><input type="checkbox" id="map-saved"> Saved only</label><label><input type="checkbox" id="map-followed"> My towns</label><label><input type="checkbox" id="map-reports"> Opening reports</label><button type="button" id="map-reset">Clear filters</button></div></details><div class="nn-map-switch"><a id="map-search-link" href="../search/">List view</a></div>
<p id="map-feedback" role="status"></p><p id="map-count" role="status">Loading mapped records…</p><div class="desktop-map-workspace"><div id="development-map" aria-label="Interactive development map"></div><section class="desktop-map-results" aria-label="Matching locations"><h2>Matching locations</h2><div id="map-list"></div><p><button id="map-more" hidden type="button">Show more</button></p></section></div>
<p>Green: business · Blue: housing · Purple: other. Only records with reported coordinates are mapped.</p>
<details id="map-transport-disclosure" open><summary>Transportation projects</summary><section id="transport-map-controls"><h2>Transportation program map</h2><p>Optional official NCDOT program layer. Scheduled years are not verified construction status. This layer has independent filters and is not included in municipal map counts.</p><label><input id="transport-map-enable" type="checkbox"> Show transportation projects</label><div class="map-controls"><div><label for="transport-map-county">Transportation county</label><select id="transport-map-county"><option value="">All counties</option></select></div><div><label for="transport-map-year">Scheduled year</label><select id="transport-map-year"><option value="">All years</option></select></div><button id="transport-map-fit" type="button" disabled>Fit transportation</button></div><p id="transport-map-status" role="status">Enable the layer to load official geography.</p><p><a href="../transportation/">Browse all transportation program listings</a></p></section></details><p><a href="../search/">Search all published development records, including those without coordinates</a>.</p>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js" defer></script><script src="../my-towns.js" defer></script><script src="../favorites.js" defer></script><script src="map.js" defer></script><script src="transport-layer.js" defer></script>"""
    (folder / "index.html").write_text(page("Explore development map", body, "../").replace("</head>",
        '<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">'
        '<link rel="canonical" href="https://nextnearby.onrender.com/map/">'
        '<meta name="description" content="Explore mapped North Carolina development records by town, category and project stage. Filter saved projects and municipal opening reports."></head>'), encoding="utf-8")
    print("Mapped records:", len(data["records"]), "without usable coordinates:", data["missing_or_invalid_coordinates"])

if __name__ == "__main__":
    generate()
