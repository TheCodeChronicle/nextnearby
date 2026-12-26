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
    """Show counties with active development or upcoming business records only."""
    from render import effective_status, project_group
    counties = set(roster(root)["counties"])
    active = set()
    configs = {}
    stages = {"proposed", "under review", "approved", "under construction", "announced", "planned", "coming soon", "pending", "in review"}
    def qualifies(p):
        return bool(p.get("name") and project_group(p) in {"business","homes","other"}
                    and effective_status(p) in stages)
    for path in (root / "towns").glob("*.json"):
        row = json.loads(path.read_text())
        county = row.get("county")
        configs[row["name"].casefold()] = county
        source = root / "data" / row["slug"] / "projects.json"
        if source.exists() and any(qualifies(p) for p in json.loads(source.read_text()).values()):
            active.add(county)
    for slug, county in (("wake","Wake"),("harnett","Harnett"),("harnett-projects","Harnett"),
                         ("johnston","Johnston"),("orange","Orange"),("durham-region","Durham")):
        path = root / "data" / "county-leads" / (slug + ".json")
        if path.exists() and any(qualifies(p) for p in json.loads(path.read_text()).get("projects", {}).values()):
            active.add(county)
    registry = root / "docs" / "business-verification" / "registry.json"
    if registry.exists():
        for row in json.loads(registry.read_text()).get("businesses", []):
            if row.get("status") in {"proposed","approved","announced","coming_soon","under_construction","under_review","planned"}:
                active.add(configs.get(row.get("town", "").casefold()))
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
    active = counties_with_results(root)
    for county in data["counties"]:
        members = [(pid, name, pop, parts) for pid, (name, _, pop, parts) in places.items() if county in parts]
        count = len(members)
        label = f'{count} incorporated ' + ('municipality' if count == 1 else 'municipalities')
        names = ' '.join(name for _, name, _, _ in members)
        tracked = sum(name.casefold() in towns for _, name, _, _ in members)
        coverage = "Development records available" if county in active else "Town pages available" if tracked or towns.get(county.casefold()+" county") else "Directory only"
        index.append(f'<article class="nn-county-card" data-coverage="{"active" if county in active else "directory"}" data-search="{escape(county+" County "+names)}"><h2>'
                     f'{county_link(county, "../")}</h2><p class="nn-county-coverage">{coverage}</p>'
                     f'<div class="nn-county-stats"><div><strong>{count}</strong><span>Municipalities</span></div><div><strong>{tracked}</strong><span>Town pages</span></div></div>'
                     f'<a class="nn-county-cta" href="../{county_path(county)}">Explore {escape(county)} County <span aria-hidden="true">→</span></a></article>')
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
    body = (f'<div class="nn-county-overview"><div><strong>{len(index)}</strong><span>NC counties</span></div><div><strong>{len(places)}</strong><span>Municipalities</span></div><div><strong>{len(active)}</strong><span>Counties with upcoming records</span></div></div><p>'
            'Browse every county. Coverage varies; a town page does not guarantee current development records.</p>'
            '<label for="query">Find a county or municipality</label><input id="query" type="search">'
            '<div class="nn-county-filter" hidden><label for="county-coverage">Coverage</label><select id="county-coverage"><option value="all">All counties</option><option value="active">Counties with upcoming records</option></select></div><p id="count" role="status"></p><div class="grid nn-county-grid">' + "".join(index) + '</div>')
    (output / "index.html").write_text(page("North Carolina counties", body, "../"), encoding="utf-8")
