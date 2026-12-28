"""Compare all generated Home targets and public indexes against a checked-out release."""
import argparse
import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote, urljoin
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
DOCS = ROOT / "docs"
BASE = "https://nextnearby.onrender.com/"


def verify(live=False):
    def read(path):
        if not live:
            return (DOCS / path).read_text()
        with urlopen(BASE+path, timeout=45) as response:
            return response.read().decode("utf8")

    def home(page):
        route = page.relative_to(DOCS).as_posix().removesuffix("index.html")
        markup = read(route if live else route+"index.html")
        links = re.findall(r'<a href="([^"]+)"[^>]*>(?:<span[^>]*>[^<]*</span>)?(?:Home|(?:← )?NextNearby home)</a>',markup)
        if not links or any(urljoin(BASE+route,link)!=BASE for link in links):
            raise ValueError("Invalid Home target in "+route)
        return route

    with ThreadPoolExecutor(max_workers=5) as pool:
        pages = list(pool.map(home, sorted(DOCS.rglob("index.html"))))
        paths = ["search/projects.json","map/projects.json","updates/events.json","business-verification/registry.json"]
        search, geo, feed, registry = [json.loads(s) for s in pool.map(read,paths)]
    from county_permit_summary import TOWNS
    summary_route="county-leads/cumberland/"
    if summary_route not in pages:
        raise ValueError("Missing county summary")
    summary=read(summary_route if live else summary_route+"index.html")
    for town in TOWNS:
        route=town.lower().replace(" ","-")+"/"
        guide=read(route if live else route+"index.html")
        if f'href="/{route}"' not in summary or not any(
            urljoin(BASE+route,link)==BASE+summary_route for link in re.findall(r'<a href="([^"]+)"',guide)
        ):
            raise ValueError("Missing county summary navigation for "+town)
    keys = set()
    for town in (ROOT/"towns").glob("*.json"):
        slug = town.stem
        for key in json.loads((ROOT/"data"/slug/"projects.json").read_text()):
            keys.add(hashlib.sha256((slug+"\\0"+key).encode()).hexdigest()[:32])
    if len(search)!=len(keys) or {r["id"] for r in search}!=keys:
        raise ValueError("Published search differs from town caches")
    mapped = geo["records"]
    ids = {r["id"] for r in mapped}
    if not ids<=keys or len(ids)!=len(mapped) or len(ids)+geo["missing_or_invalid_coordinates"]!=len(keys):
        raise ValueError("Map and search do not reconcile")
    if any(r["id"] not in keys for r in feed):
        raise ValueError("Orphaned update")
    businesses = registry["businesses"]
    if len({r["id"] for r in businesses}) != len(businesses):
        raise ValueError("Repeated business ID")
    listing_ids = {b["id"] for b in businesses}
    linked = {p["id"]:p.get("businesses", []) for p in search}
    if any(b["id"] not in listing_ids for items in linked.values() for b in items):
        raise ValueError("Search tenant missing from directory")
    if any(p.get("businesses", []) != linked[p["id"]] for p in mapped):
        raise ValueError("Map and search tenants differ")
    sites = geo.get("business_locations", [])
    links = [b["id"] for p in mapped + sites for b in p.get("businesses", [])]
    if len(set(links)) != len(links) or not set(links) <= listing_ids:
        raise ValueError("Duplicate or unknown business marker")
    if any(b["id"] not in links for b in businesses if b.get("coordinates")):
        raise ValueError("Missing business location")
    if any(not p.get("directory_only") or p.get("id") or not p.get("businesses") for p in sites):
        raise ValueError("Directory markers must be separate from municipal projects")
    print(dict(business_markers=len(links),additional_sites=len(sites)))
    print(dict(live=live, pages=len(pages), search=len(keys), mapped=len(ids),
               unmapped=len(keys)-len(ids), events=len(feed), businesses=len(businesses)))


def verify_assets():
    """Check every deployed file against the release checkout, including icons and scripts."""
    def check(path):
        relative = path.relative_to(DOCS).as_posix()
        expected = path.read_bytes()
        digest = hashlib.sha256(expected).hexdigest()
        route = relative.removesuffix("index.html") if path.name == "index.html" else relative
        try:
            with urlopen(BASE + quote(route) + "?revision=" + digest[:16], timeout=45) as response:
                content = response.read()
                if relative in {"seo-health.json", "town-health.json"}:
                    local, remote = json.loads(expected), json.loads(content)
                    local.pop("built", None)
                    remote.pop("built", None)
                    if local == remote:
                        return None
                if hashlib.sha256(content).hexdigest() != digest:
                    return relative + " differs"
        except OSError as error:
            return relative + " " + str(error)

    paths = sorted(p for p in DOCS.rglob("*") if p.is_file() and not p.name.startswith("."))
    with ThreadPoolExecutor(max_workers=5) as pool:
        errors = list(filter(None, pool.map(check, paths)))
    if errors:
        raise ValueError("Release mismatches\n" + "\n".join(errors))
    print(f"Verified {len(paths)} deployed files against checkout")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live",action="store_true")
    parser.add_argument("--assets", action="store_true", help="Also compare deployed bytes with this checkout")
    args = parser.parse_args()
    verify(args.live)
    if args.assets:
        if not (DOCS / 'seo-health.json').exists():
            raise SystemExit('Run node build-static.mjs in a clean checkout before comparing Render assets.')
        verify_assets()
