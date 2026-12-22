"""Shared NC county directory. Geographic membership never creates a project."""
import json
from functools import lru_cache
from html import escape
from pathlib import Path
from validate_regions import unique_object

ROOT = Path(__file__).resolve().parent


@lru_cache
def roster(root=ROOT):
    return json.loads((root / "nc-municipalities.json").read_text(), object_pairs_hook=unique_object)



def counties_with_results(root=ROOT, towns=()):
    """Coverage is a navigation signal, never a geographical or SEO restriction."""
    counties = set(roster(root)["counties"])
    active = set()
    configs = {}
    for path in (root / "towns").glob("*.json"):
        row = json.loads(path.read_text())
        configs[row["name"].casefold()] = row.get("county")
    for row in towns:
        if any(row.get(k, 0) for k in ("project_total", "business", "commercial_leads")):
            active.add(row.get("county"))
    # Keep county-level cached leads eligible even during temporary source outages.
    for slug, county in (("wake","Wake"),("harnett","Harnett"),("harnett-projects","Harnett"),
                         ("johnston","Johnston"),("orange","Orange"),("durham-region","Durham")):
        path = root / "data" / "county-leads" / (slug + ".json")
        if path.exists() and json.loads(path.read_text()).get("projects"):
            active.add(county)
    registry = root / "docs" / "business-verification" / "registry.json"
    if registry.exists():
        for row in json.loads(registry.read_text()).get("businesses", []):
            name = row.get("town", "").casefold()
            # Do not attribute a shared town's record to every county it overlaps.
            active.add(configs.get(name))
    return active & counties

def county_path(county):
    return "counties/" + county.lower().replace(" ", "-") + "/"


def county_link(county, base):
    return f'<a href="{base}{county_path(county)}">{escape(county)} County</a>'


def nearby_links(name):
    counties = [name[:-7]] if name.endswith(" County") else next(
        (parts for town, _, _, parts in roster()["municipalities"].values() if town == name), [])
    links = [county_link(c, "../") for c in counties if c in roster()["counties"]]
    return '<p>Browse all municipalities in ' + ' · '.join(links) + '</p>' if links else ""


def regional_groups(towns):
    """Keep county datasets separate and reuse a single tracked page across county lines."""
    regions = json.loads((ROOT / "regions.json").read_text())["regions"]
    groups = {c: [] for region in regions for c in region["coverage_counties"]}
    for town in towns:
        groups.setdefault(town.get("county", "Wake"), [])
    known = {t["name"]: t for t in towns}
    for pid, (name, _, _, parts) in roster()["municipalities"].items():
        town = known.pop(name, None)
        for county in parts:
            if county in groups:
                entry = town or {"name": name, "directory": county_path(county) + "#" + pid}
                groups.setdefault(county, []).append(dict(entry, county=county))
    for t in known.values():
        groups.setdefault(t.get("county", "Wake"), []).append(t)
    return groups


def publish(root, catalog, towns, page):
    data = roster(root)
    places = data["municipalities"]
    output = root / "docs" / "counties"
    output.mkdir(parents=True, exist_ok=True)
    index = []
    for county in data["counties"]:
        members = [(pid, name, pop, parts) for pid, (name, _, pop, parts) in places.items() if county in parts]
        count = len(members)
        label = f'{count} incorporated ' + ('municipality' if count == 1 else 'municipalities')
        names = ' '.join(name for _, name, _, _ in members)
        index.append(f'<article data-search="{escape(county+" County "+names)}"><h2>'
                     f'{county_link(county, "../")}</h2><p>{label}</p></article>')
        cards = []
        for pid, name, pop, parts in members:
            slug = towns.get(name.casefold())
            action = (f'<a href="../../{escape(slug)}/">View town records &rarr;</a>' if slug else
                      '<p>Directory only · Municipal records pending</p>')
            shared = [county_link(c, "../../") for c in parts if c != county]
            more = '<p>Also in ' + ' · '.join(shared) + '</p>' if shared else ''
            if name in data["additional_counties"]:
                other, source = data["additional_counties"][name]
                more += f'<a href="{escape(source)}">{escape(other)} boundary source</a>'
            cards.append(f'<article id="{pid}" data-search="{escape(name)}"><h2>{escape(name)}</h2>'
                         f'<p>2025 population estimate · {pop:,} across the municipality</p>{more}{action}</article>')
        body = f'<p><a href="../">All NC counties</a> · {label}</p>'
        slug = towns.get(county.casefold()+" county")
        if slug:
            body += f'<p><a href="../../{escape(slug)}/">Browse {escape(county)} County planning records</a></p>'
        if county == "Wake":
            body += '<p><a href="../../business-verification/?town=wake-all">Wake area businesses</a> · <a href="../../county-leads/wake/">County commercial permits</a></p>'
        if cards:
            body += ('<label for="query">Find a municipality</label><input id="query" type="search">'
                     '<p id="count" role="status"></p><div class="grid">' + "".join(cards) + '</div>')
        else:
            body += '<p>The state roster lists no incorporated municipalities here. Unincorporated communities are outside this count.</p>'
        communities = [escape(p["name"]) for p in catalog["places"].values()
                       if county in p["counties"] and p["type"] == "unincorporated_community"]
        if communities:
            body += '<h2>Other communities</h2><p>' + ' · '.join(communities) + '</p>'
        body += (f'<p><a href="https://demography.osbm.nc.gov/explore/assets/2025-standard-population-estimates/">'
                 f'NC State Demographer</a> · July 1, 2025 estimates. Directory reviewed {data["checked"]}. '
                 'Shared municipalities appear in each county. Population figures cover the whole municipality.</p>')
        folder = root / "docs" / county_path(county)
        folder.mkdir(exist_ok=True)
        (folder / "index.html").write_text(page(county+" County", body, "../../"), encoding="utf-8")
    body = (f'<p>{len(index)} counties · {len(places)} incorporated cities, towns and villages. '
            'Development records are available for selected municipalities.</p>'
            '<label for="query">Find a county or municipality</label><input id="query" type="search">'
            '<p id="count" role="status"></p><div class="grid">' + "".join(index) + '</div>')
    (output / "index.html").write_text(page("North Carolina counties", body, "../"), encoding="utf-8")
