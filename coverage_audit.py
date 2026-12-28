"""Read public caches only. Generate an internal inventory outside the Pages root."""
import json
import re
from collections import Counter
from html import escape
from pathlib import Path
from publish_map import collect as map_inventory
from research_queue import build, normalize
from source_records import public_url, reversed_dates
from render import PLACEHOLDER_DATE

ROOT = Path(__file__).resolve().parent


def preserve(previous, current):
    """Keep reviewed decisions on exact-key collisions. Queue conflicting evidence."""
    conflicts = []
    for key, old in previous.items():
        if not (old.get("manual_review") or old.get("link_label") in ("Research source", "December 2026 municipal report")):
            continue
        new = current.get(key)
        if new and new != old:
            conflicts.append(dict(key=key, incoming=new))
        current[key] = old
    return conflicts


def archive_missing(folder, previous, current, day):
    """A disappeared source row is not evidence of cancellation."""
    path = folder / "project-archive.json"
    missing = previous.keys() - current.keys()
    if not missing:
        return
    history = read(path)
    for key in sorted(missing):
        history.setdefault(key, []).append(dict(absent_on=day.isoformat(), project=previous[key]))
    path.write_text(json.dumps(history, indent=2, sort_keys=True))


def read(path):
    return json.loads(path.read_text()) if path.exists() else {}


def area(name, county):
    if county != "Wake":
        return county
    if name in ("Garner", "Holly Springs", "Fuquay-Varina"):
        return "Southern Wake"
    if name in ("Knightdale", "Wendell", "Zebulon"):
        return "Eastern Wake"
    if name in ("Cary", "Apex", "Morrisville"):
        return "Western Wake"
    return "Greater Raleigh"


def quality_indicators(*, records, missing_links, conflicts, mapped, coordinate_conflicts,
                       source_states, last_success, groups, as_of):
    """Measure observable cache quality, not completeness of municipal activity."""
    from datetime import date
    def ratio(numerator, denominator):
        return round(100 * max(0, min(numerator, denominator)) / denominator) if denominator else None

    known = [s for s in source_states if s in ("available", "source_error")]
    health = ratio(known.count("available"), len(known)) if len(known) == len(source_states) else None
    try:
        age = (as_of - date.fromisoformat(last_success)).days
        freshness = 100 if 0 <= age <= 7 else 75 if 7 < age <= 30 else 40 if 30 < age <= 90 else 0 if age > 90 else None
    except (ValueError, TypeError):
        freshness = None
    metrics = {
        "source_health": health,
        "freshness": freshness,
        "source_links": ratio(records - missing_links, records),
        "timeline_consistency": ratio(records - conflicts, records),
        "category_representation": ratio(sum(bool(groups.get(k)) for k in ("business", "homes", "other")), 3) if records else None,
        "map_coverage": ratio(max(0, mapped - coordinate_conflicts), records),
    }
    weights = dict(source_health=25, freshness=20, source_links=20,
                   timeline_consistency=15, category_representation=10, map_coverage=10)
    measured = sum(weights[k] for k, v in metrics.items() if v is not None)
    # Suppress the composite if any component is unknown rather than rewarding missing evidence.
    score = round(sum(weights[k] * v for k, v in metrics.items() if v is not None) / 100) if measured == 100 else None
    return dict(score=score, measured_weight=measured, indicators=metrics)


def audit(root=ROOT, *, as_of=None):
    from datetime import date
    as_of = as_of or date.today()
    catalog = read(root / "regions.json")
    project_counts = Counter(p["slug"] for p in map_inventory(root)["records"])
    places = {k.removeprefix("nc-"): v for k, v in catalog["places"].items()}
    towns = {p.stem: read(p) for p in (root / "towns").glob("*.json")}
    counties = {c for region in catalog["regions"] for c in region["coverage_counties"]}
    for county in counties:
        slug = county.lower().replace(" ", "-") + "-county"
        places.setdefault(slug, dict(name=county+" County", primary_county=county,
                                      regions=[r["id"] for r in catalog["regions"] if county in r["coverage_counties"]]))
    regional = Counter(x["area"] for x in (read(root/"regional-reviews.json") or []))
    rows = []
    for slug in sorted(set(places) | set(towns)):
        place, town = places.get(slug, {}), towns.get(slug, {})
        name = town.get("name") or place["name"]
        county = town.get("county", place.get("primary_county", "Wake"))
        data = root / "data" / slug
        state = read(data / "state.json")
        records = list(read(data / "projects.json").values())
        groups = Counter(p.get("group", "unknown") for p in records)
        names = Counter(re.sub(r'[^a-z0-9]', '', p['name'].lower()) for p in records)
        tasks = []
        conflicts = sum(reversed_dates(p, PLACEHOLDER_DATE) for p in records)
        if conflicts:
            tasks.append(f"Check {conflicts} conflicting timelines")
        no_link = sum(not public_url(name,p) for p in records)
        if no_link:
            tasks.append(f"Locate {no_link} missing sources")
        missing_points = len(records) - project_counts[slug]
        if missing_points:
            tasks.append(f"Verify {missing_points} missing map locations")
        if any(p.get("coordinate_conflict") for p in records):
            tasks.append("Resolve conflicting GIS points")
        metadata = sum(bool(a.get("metadata_only")) for a in state.get("agendas",{}).values())
        if metadata:
            tasks.append(f"Read {metadata} metadata-only packets")
        archived = read(data / "project-archive.json")
        if archived:
            tasks.append(f"Reconcile {len(archived)} archived keys")
        if regional[name] and not town:
            tasks.append(f"Recheck {regional[name]} separate regional findings")
        if not town:
            tasks.append("Check county leads and onboard sources" if slug.endswith("-county") else "Onboard municipality")
        if county not in place.get("counties", [county]):
            tasks.append("Check county assignment")
        if not groups["business"]:
            tasks.append("Find commercial projects")
        if not groups["homes"]:
            tasks.append("Find housing")
        failures = [k for k,v in state.items() if k.endswith("_coverage") and v == "source_error"]
        if state.get("agenda_archive_gaps"):
            tasks.append("Check archived agenda replacements")
        if state.get("agenda_errors"):
            failures.append("agendas")
        if failures:
            tasks.append("Repair sources")
        if state.get("project_coverage") != "available":
            tasks.append("Check GIS/API")
        if not state.get("agendas") or state.get("agenda_result_count") == 0:
            tasks.append("Check agenda archive")
        if any(n>1 for n in names.values()):
            tasks.append("Compare repeated names by site")
        if state.get("review_conflicts"):
            tasks.append("Reconcile manual conflicts")
        checked = [p["verified_on"] for p in records if p.get("verified_on")]
        if len(checked)<len(records):
            tasks.append(f"Review {len(records)-len(checked)} statuses/openings without manual dates")
        sources = [town[k]["type"] for k in ("agendas","projects") if town and town[k]["type"] != "none"]
        for key in ("permit","supplement"):
            if key+"_coverage" in state:
                label = "Harnett GIS" if county=="Harnett" and key=="supplement" else key
                sources.append(label+" "+state[key+"_coverage"])
        source_states = [state.get(k+"_coverage", "unknown") for k in ("project", "permit", "supplement") if k+"_coverage" in state or (k=="project" and town and town.get("projects", {}).get("type") not in (None, "none"))]
        if town and town.get("agendas", {}).get("type") not in (None, "none"):
            source_states.append("source_error" if state.get("agenda_errors") else "available" if state.get("agenda_success") else "unknown")
        success = max((v for k,v in state.items() if k.endswith("_success") and isinstance(v,str)), default="—")
        if slug.endswith("-county"):
            for path in sorted((root / "data" / "county-leads").glob(slug[:-7]+"*.json")):
                lead = read(path)
                sources.append(path.stem+" leads "+lead.get("coverage","unknown"))
                source_states.append(lead.get("coverage", "unknown"))
                if lead.get("coverage") == "source_error":
                    failures.append(path.stem)
                if lead.get("last_success"):
                    success = max("" if success=="—" else success, lead["last_success"])
        if name == "Mebane" and not town:
            tasks.append("Replace historical parcel layer for current activity")
        if name == "Fayetteville":
            tasks.append("Check city report access (HTTP 403 on initial probe)")
        if name == "Cumberland County":
            tasks.append("Review staged cases before publication")
        grade = "Partial" if not town and sources else "Unconnected" if not town else "Critical" if failures or len(records)<5 else "Partial" if tasks else "Monitor"
        quality = quality_indicators(records=len(records), missing_links=no_link, conflicts=conflicts,
            mapped=project_counts[slug], coordinate_conflicts=0, source_states=source_states,
            last_success=success, groups=groups, as_of=as_of)
        display = lambda v: "—" if v is None else str(v)
        rows.append([name, area(name,county), ", ".join(place.get("regions",[])), grade, len(records),
                     groups["business"], groups["homes"], len(state.get("agendas",{})),
                     ", ".join(sources), state.get("project_coverage","—"), success, max(checked,default="—"),
                     ", ".join(failures), len(records)-missing_points, missing_points, " · ".join(tasks), display(quality["score"]),
                     quality["measured_weight"], *[display(v) for v in quality["indicators"].values()]])
    return sorted(rows,key=lambda r: (["Critical","Partial","Monitor","Unconnected"].index(r[3]),r[4],r[0]))


HEAD = "Location|Area|Regions|Priority|Records|Business|Homes|Agendas|Configured|Project feed|Last source success|Latest manual check|Errors|Mapped|Unmapped|Research|Quality score (internal)|Measured weight (%)|Source health|Freshness|Source links|Timeline consistency|Category representation|Map coverage".split("|")


def candidate_review(root=ROOT):
    """Cross-check candidates without interpreting a name match as new evidence."""
    queue = build(root)
    if queue["errors"]:
        raise ValueError(queue["errors"])
    registry = read(root/"docs"/"business-verification"/"registry.json")
    names = {(normalize(b["town"]), normalize(b["name"])) for b in registry["businesses"]}
    review = []
    for r in queue["records"]:
        place = normalize(r["jurisdiction"])
        short = re.split(r" — | at ",r["name"],maxsplit=1)[0]
        flags = set(r["flags"])
        if flags & {"conflicting_evidence","negative_status_review","possible_research_duplicate"}:
            action = "Resolve conflict or duplicate"
        elif "event_not_opening" in flags or "chamber service" in place or "postal area" in place:
            action = "Verify event or jurisdiction"
        elif (place,normalize(short)) in names:
            action = "Compare registry location"
        elif r["municipal_exact_matches"] or r["municipal_alias_matches"]:
            action = "Compare existing project"
        else:
            action = "Check primary source"
        review.append((place.title(),r["name"],action,r["id"],r["source"]))
    return sorted(review)


def generate():
    rows = audit()
    review = candidate_review()
    totals = Counter(r[2] for r in review)
    summary = " · ".join(f"{k} ({n})" for k,n in sorted(totals.items()))
    business_totals = Counter(b["town"] for b in read(ROOT/"docs"/"business-verification"/"registry.json")["businesses"])
    summary += "\n\nBusiness directory by town — " + ", ".join(f"{k} ({n})" for k,n in sorted(business_totals.items()))
    note = ("Direct project caches only. County leads and unassigned candidates excluded. "
            "Shared locations count once. A dash means unknown. Success means a nonempty extraction. "
            "Critical means fewer than five projects or a source error. Counts do not prove completeness. "
            "Quality indicators describe cached records only, not completeness or factual accuracy. "
            "Source links do not establish independent verification. Timeline consistency measures detected conflicts only. "
            "Freshness reflects the latest recorded success, not every feed. Category representation measures presence only. "
            "Map coverage measures mapped records, not coordinate precision. A composite is withheld when any component is unknown.")
    note += "\n\nResearch queue — " + summary + ". Names are screening matches only."
    table = lambda row: "| " + " | ".join(map(str,row)) + " |"
    Path("COVERAGE.md").write_text("# Coverage ledger\n\n"+note+"\n\n"+table(HEAD)+"\n"+
        table(["---"]*len(HEAD))+"\n"+"\n".join(map(table,rows))+"\n")
    html = """<!doctype html><meta charset=utf-8><title>Coverage review</title>
    <style>body{font:15px system-ui;color:#132943;margin:2rem}input,select{padding:.7rem}
    table{border-collapse:collapse;font-size:14px}td,th{padding:.7rem;text-align:left;min-width:85px}
    th{position:sticky;top:0;background:#163653;color:white}tr:nth-child(even){background:#edf5fa}
    td:nth-child(16){min-width:260px}td:first-child{position:sticky;left:0;background:#daf1ee}</style>
    <h1>NextNearby · Coverage review</h1><p>""" + note + """</p>
    <input aria-label="Filter locations and tasks" placeholder="Town, region or task">
    <select aria-label="Priority"><option value="">All priorities</option><option>Critical</option>
    <option>Partial</option><option>Unconnected</option><option>Monitor</option></select> <output></output>
    <table><thead><tr>""" + "".join("<th>"+x+"</th>" for x in HEAD)+"</tr></thead><tbody>"
    for row in rows:
        html += "<tr>"+"".join("<td>"+escape(str(x))+"</td>" for x in row)+"</tr>"
    html += '</tbody></table><h2>Research candidates</h2><p>Filter by name or municipality above. Priority applies to the municipal table only.</p>'
    html += '<table id="queue"><thead><tr><th>Area</th><th>Candidate</th><th>Next check</th><th>Research ID</th><th>Evidence</th></tr></thead><tbody>'
    for area_name, candidate, action, identity, source in review:
        link = f'<a href="{escape(source)}" rel="noreferrer">Source</a>' if str(source).startswith("https://") else "Review URL"
        html += "<tr>"+"".join("<td>"+escape(x)+"</td>" for x in (area_name,candidate,action,identity))+"<td>"+link+"</td></tr>"
    Path("coverage-review.html").write_text(html+"""</tbody></table><script>
    const q=document.querySelector('input'),p=document.querySelector('select');
    function filter(){let n=0;for(const r of document.querySelectorAll('table:not(#queue) tbody tr')){
    r.hidden=!!((p.value&&p.value!==r.cells[3].textContent)||!r.textContent.toLowerCase().includes(q.value.toLowerCase()));
    if(!r.hidden)n++}let leads=0;for(const r of document.querySelectorAll('#queue tbody tr')){
    r.hidden=!r.textContent.toLowerCase().includes(q.value.toLowerCase());if(!r.hidden)leads++}
    document.querySelector('output').value=n+' locations · '+leads+' candidates'}
    q.oninput=p.onchange=filter;filter()</script>""")


if __name__ == "__main__":
    generate()
