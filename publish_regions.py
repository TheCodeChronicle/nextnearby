"""Generate public regional directories from the validated catalog."""
import html
from municipal_directory import county_link, county_path, publish, hub_fallback
import json
from pathlib import Path
from validate_regions import validate, unique_object

ROOT = Path(__file__).resolve().parent
def esc(value):
    return html.escape(str(value), quote=True)

def reviews(root, region):
    from datetime import date
    from urllib.parse import urlsplit
    path = root / "regional-reviews.json"
    if not path.exists():
        return ""
    seen = set()
    cards = []
    for row in json.loads(path.read_text()):
        if row["region"] != region:
            continue
        # A full municipal page supersedes the regional preview.
        if row["area"] in ("Fayetteville","Mebane","Hope Mills") and (root/"towns"/(row["area"].lower().replace(" ","-")+".json")).exists():
            continue
        key = (row["area"].casefold(), row["name"].casefold())
        url = urlsplit(row["source"])
        if key in seen or url.scheme != "https" or not url.hostname or url.username is not None:
            raise ValueError("Duplicate review or invalid source")
        seen.add(key)
        checked = date.fromisoformat(row["checked"])
        cards.append(f'<article><p>{esc(row["area"])} · {esc(row["status"])}</p>'
                     f'<h3>{esc(row["name"])}</h3><p>{esc(row["details"])}</p>'
                     f'<a href="{esc(row["source"])}" rel="noopener">Source checked {checked}</a></article>')
    if not cards:
        return ""
    return ('<details><summary>Regional research (' + str(len(cards)) + ')</summary>'
            '<p>Selected findings as of each check date. Excluded from municipal totals.</p>'
            '<div class="grid">' + "".join(cards) + '</div></details>')


def generate(root=ROOT):
    catalog = json.loads((root / "regions.json").read_text(), object_pairs_hook=unique_object)
    errors = validate(catalog)
    if errors:
        raise ValueError("; ".join(errors))
    towns = {}
    for path in (root / "towns").glob("*.json"):
        town = json.loads(path.read_text())
        if (root / "docs" / town["slug"] / "index.html").is_file():
            towns[town["name"].casefold()] = town["slug"]
    output = root / "docs" / "regions"
    output.mkdir(parents=True, exist_ok=True)
    publish(root, catalog, towns, page)
    options = []
    for region in sorted(catalog["regions"], key=lambda r: (r["status"] != "active", r.get("priority") != "high", r["name"])):
        rid = region["id"]
        status = "Active edition" if region["status"] == "active" else "Expansion planned"
        if rid == "nc-fayetteville":
            cumberland = [catalog["places"][pid] for pid in region["place_ids"]
                          if catalog["places"][pid]["primary_county"] == "Cumberland"]
            active = sum(p["name"].casefold() in towns for p in cumberland)
            status = f"Cumberland County · {active} of {len(cumberland)} municipal pages available"
        intro = ""
        if rid in ("nc-triangle","nc-fayetteville") and "harnett county" in towns:
            intro = '<article><h2><a href="../../harnett-county/">Harnett County</a></h2><p>Eight municipalities including shared towns, 13 townships, county projects and permit records</p></article>'
        links = " · ".join(county_link(c, "../../") for c in sorted(region["coverage_counties"]))
        intro += '<h2>County directories</h2><p>' + links + '</p>'
        cards = []
        for pid in sorted(region["place_ids"], key=lambda p: (rid == "nc-fayetteville" and catalog["places"][p]["primary_county"] != "Cumberland",catalog["places"][p]["name"])):
            place = catalog["places"][pid]
            slug = towns.get(place["name"].casefold())
            label = esc(place["name"])
            counties = " · ".join(county_link(c, "../../") for c in place["counties"])
            coverage = "Town records available" if slug else "Directory only"
            link = f'<a class="nn-county-cta" href="../../{esc(slug)}/">Explore {label} <span aria-hidden="true">→</span></a>' if slug else f'<a class="nn-county-cta" href="../../{county_path(place["primary_county"])}#{pid}">Town details <span aria-hidden="true">→</span></a>'
            if place["type"] == "unincorporated_community":
                coverage = "Unincorporated community"
                link = ""
            if not slug and place["type"] != "unincorporated_community":
                link += hub_fallback(root, place["name"], place["counties"], "../../")
            cards.append(f'<article class="nn-county-card nn-region-community" data-coverage="{"available" if slug else "directory"}" data-search="{esc(place["name"] + " " + ", ".join(place["counties"]))}"><h2>{label}</h2><p class="nn-region-counties">{counties}</p><p class="nn-county-coverage">{coverage}</p>{link}</article>')
        folder = output / rid
        folder.mkdir(exist_ok=True)
        (folder / "index.html").write_text(page(region["name"], f'<p>{status}. Existing shared town pages may have incomplete coverage.</p>{intro}{reviews(root,rid)}<label for="query">Find a town or county</label><input id="query" type="search"><p id="count" role="status"></p><div class="grid nn-county-grid">{"".join(cards)}</div>', "../../"), encoding="utf-8")
        available = sum(catalog["places"][pid]["name"].casefold() in towns for pid in region["place_ids"])
        options.append(f'<article class="nn-county-card" data-coverage="{"active" if region["status"] == "active" else "directory"}"><h2><a href="{esc(rid)}/">{esc(region["name"])}</a></h2><p class="nn-county-coverage">{status}</p><div class="nn-county-stats"><div><strong>{len(cards)}</strong><span>Designated locations</span></div><div><strong>{available}</strong><span>Town pages</span></div></div><a class="nn-county-cta" href="{esc(rid)}/">Explore region <span aria-hidden="true">→</span></a></article>')
    (output / "index.html").write_text(page("Explore North Carolina", '<p><a href="../counties/">Browse all 100 NC counties</a> · Choose your region. Planned markets do not yet have full research coverage.</p><div class="grid nn-county-grid">' + "".join(options) + "</div>", "../"), encoding="utf-8")

def page(title, body, base):
    active = "businesses" if title == "New & Upcoming Businesses" else "search" if title == "Search developments" else "map" if title == "Explore development map" else "saved" if title == "Saved developments" else "updates" if title == "Development updates" else "regions"
    current = ' aria-current="page"'
    nav = "".join(f'<a href="{base}{path}"{current if key == active else ""}><span aria-hidden="true">{icon}</span>{label}</a>'
        for key,path,icon,label in [("discover","","⌂","Home"),("map","map/","◎","Map"),("search","search/","⚲","Search"),("saved","saved/","♡","Saved"),("regions","regions/","◇","Regions")])
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="theme-color" content="#0c192b"><title>NextNearby | {esc(title)}</title><link rel="icon" href="{base}nextnearby-icon-v2.svg"><link rel="apple-touch-icon" href="{base}nextnearby-touch-v2.png"><link rel="stylesheet" href="{base}premium.css"><link rel="stylesheet" href="{base}premium-explore.css"></head><body class="premium-explore"><div class="premium-shell"><header class="premium-header"><a class="wordmark" aria-label="NextNearby home" href="{base}">Next<span>Nearby</span>.</a><button id="appearance" type="button" aria-label="Change appearance">System</button></header><main><section class="hero"><p class="eyebrow">LOCAL DISCOVERY</p><h1>{esc(title)}</h1><p>Discover what's next, nearby.</p></section>{body}</main><footer><a href="{base}regions/">All regions</a> · <a href="{base}">Home</a><p>Public records may be incomplete. Planned markets do not yet have full coverage.</p></footer></div><nav class="bottom-nav" aria-label="Main navigation">{nav}</nav><script src="{base}premium-town.js" defer></script><script src="{base}premium-explore.js" defer></script></body></html>"""


if __name__ == "__main__":
    generate()
