"""Publish searchable municipal project summaries, excluding supplemental research."""
import json
import source_records
import hashlib
from datetime import date
from opening_reviews import load_reviews, load_reports, publication, report_health
from pathlib import Path
import render
from business_evidence import opening_label
from verified_tenants import tenants
from publish_business_registry import project_listings
from publish_regions import page
from business_categories import tags, CATEGORIES

ROOT = Path(__file__).resolve().parent

def milestone_months(project, today):
    """Retain each independently reported milestone, never infer missing events."""
    result = {}
    for _, key in render.STAGES:
        value = render.real_date((project.get("dates") or {}).get(key))
        if not isinstance(value, str):
            continue
        try:
            day = date.fromisoformat(value)
        except ValueError:
            continue
        if day.isoformat() == value and day <= today:
            result[key] = value[:7]
    return result


def tracking_id(slug, key):
    """Preserve the historical separator used by saved searches and archives."""
    return hashlib.sha256((slug+"\\0"+str(key)).encode()).hexdigest()[:32]


def collect(root, timeline=None, today=None):
    today = today or date.today()
    rows = []
    reviews = load_reviews(root)
    reports = load_reports(root)
    extra = project_listings(root,today)
    for path in sorted((root / "towns").glob("*.json")):
        town = json.loads(path.read_text())
        slug = town["slug"]
        source = root / "data" / slug / "projects.json"
        if not source.is_file() or not (root / "docs" / slug / "index.html").is_file():
            continue
        for key, p in json.loads(source.read_text()).items():
            if not p.get("name"):
                continue
            group = render.project_group(p)
            if group not in {"business", "homes", "other"}:
                continue
            rows.append(dict(id=tracking_id(slug, key), name=p["name"], town=town["name"], county=town.get("county", ""),
                             slug=slug, group=group, business_categories=tags(p, group), stage=render.effective_status(p) or "unknown",
                             description=p.get("description") or "",
                             opening=opening_label(p) if group == "business" else "",
                             kind="Municipal development record"))
            if p.get("township"):
                rows[-1]["township"]=p["township"]
            if slug=="harnett-county":
                rows[-1]["kind"]="County development record"
            if action := source_records.action_context(town["name"], p):
                rows[-1]["date_context"], rows[-1]["action_source"] = action
            if evidence := source_records.date_evidence(town["name"], p):
                rows[-1]["date_evidence"] = evidence
            record_url = source_records.public_url(town["name"],p)
            if isinstance(record_url,str) and record_url.startswith("https://"):
                rows[-1]["record_source"] = record_url
            if source_records.reversed_dates(p,render.PLACEHOLDER_DATE):
                rows[-1]["date_conflict"] = True
                rows[-1]["date_conflict_pairs"] = source_records.conflict_pairs(p,render.PLACEHOLDER_DATE)
            rows[-1].update(publication(reviews, reports, rows[-1], p, today))
            businesses=tenants(town["name"],p,today,root)
            linked = extra.get((town["name"], key))
            if linked:
                businesses.append(linked)
            if businesses:
                rows[-1]["businesses"]=businesses
                rows[-1]["opening"]=businesses[0]["label"] if len(businesses)==1 else "See individual business statuses below."
            if timeline is not None:
                timeline[rows[-1]["id"]] = {} if rows[-1].get("date_conflict") else milestone_months(p,today)
    return sorted(rows, key=lambda r: (r["name"].casefold(), r["town"]))

def generate(root=ROOT):
    folder = root / "docs" / "search"
    folder.mkdir(parents=True, exist_ok=True)
    from datetime import datetime
    from zoneinfo import ZoneInfo
    today = datetime.now(ZoneInfo("America/New_York")).date()
    timeline = {}
    rows = collect(root,timeline,today)
    health=report_health(load_reports(root),load_reviews(root),rows,today)
    print("Municipal opening report review:",health)
    if any(health[k] for k in ("due_in_seven_days","expired","missing","changed","future")):
        print("::warning::Municipal opening reports need review. Check report counts above.")
    history = {"as_of":today.isoformat(), "months":timeline}
    (folder / "milestones.json").write_text(json.dumps(history,separators=(",",":")),encoding="utf-8")
    (folder / "projects.json").write_text(json.dumps(rows, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    # Keep homepage update semantics identical to the full search index.
    tracking_fields = ("id", "name", "town", "county", "slug", "group",
                       "business_categories", "stage", "description", "opening_source", "record_source", "action_source", "opening")
    tracking = [{key: row[key] for key in tracking_fields if key in row} for row in rows]
    (folder / "tracking.json").write_text(json.dumps(tracking, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    options = "".join(f'<option value="{key}">{label}</option>' for key,label in CATEGORIES.items())
    body = """<p><a href="../business-verification/">New &amp; Upcoming Businesses</a>.</p><p>Find planned and ongoing projects in the towns we cover. A finished project does not mean a business is open. Some records may refer to the same project.</p>
<details class="intel"><summary>What do project statuses mean?</summary><p>Proposed: A project has been suggested but may not be approved.</p><p>Under review: Local officials are reviewing the plans.</p><p>Approved: An approval has been granted, but construction may not have started.</p><p>Under construction: Construction has been reported as underway.</p><p>Completed: The recorded project is complete. Individual businesses may not be open.</p></details>
<div class="desktop-search-workspace"><div class="desktop-search-filters"><label for="project-query">Business, project, address or town</label><input id="project-query" type="search" placeholder="Search projects">
<div class="filter-grid"><div><label for="category">Category</label> <select id="category"><option value="">All categories</option><option value="business">Business</option><option value="homes">Housing</option><option value="other">Other</option></select></div><div><label for="town">Location</label> <select id="town"><option value="">All locations</option></select></div></div>
<div class="nn-search-toolbar"><a href="../map/" id="search-map-link">Map view</a></div><details id="advanced-filters" open><summary>More filters <span id="active-filter-count"></span></summary><label for="business-category">Possible business type</label><select id="business-category"><option value="">All business types</option>""" + options + """</select><p class="muted">These categories help you find projects. They do not confirm which businesses will open.</p>
<div class="filter-grid"><div><label for="stage-filter">Reported stage</label><select id="stage-filter"><option value="">All stages</option></select></div>
<div><label for="reset-filters">Search controls</label><button type="button" id="reset-filters">Clear filters</button></div></div>
<label class="following-filter"><input type="checkbox" id="opening-only"> Only show openings reported by a source</label>
<p class="muted" id="opening-note" hidden>Reports describe a past opening. Check with the business for current hours.</p>
<p><label class="following-filter"><input type="checkbox" id="following-only"> Only show my towns</label></p></details></div><div class="desktop-search-results"><details class="intel" id="watches"><summary>Saved search alerts<span id="watch-count"></span></summary>
<p>Save up to 10 searches on this device. Check here on your next visit for new matches and stage changes. One record can appear in multiple alerts.</p>
<button type="button" id="save-watch">Track current search</button><p role="status" id="watch-note"></p><div id="watch-list"></div>
</details><details class="intel" id="intel"><summary>Local insights</summary>
<p>These totals match your search filters. Information varies by location, and some records may describe the same project.</p>
<div id="metrics"></div>
<section class="trends" aria-labelledby="trend-heading">
<h2 id="trend-heading">Monthly activity</h2>
<p>Dates reported for projects in your filtered results. Missing dates and changes in coverage can affect the totals. Completion does not confirm an opening. <a href="../updates/">See recent record changes</a></p>
<div class="filter-grid"><div><label for="trend-event">Project progress</label><select id="trend-event"><option value="proposed">Proposals</option><option value="approved">Approvals</option><option value="construction_start">Construction starts</option><option value="completed">Completions</option></select></div>
<div><label for="trend-span">Full months</label><select id="trend-span"><option value="6">Last 6</option><option value="12">Last 12</option></select></div></div>
<p role="status" id="trend-summary">Open Local insights to see monthly activity.</p>
<div id="trend-chart"></div><div id="trend-detail"></div>
<button type="button" id="trend-retry" hidden>Retry timeline</button>
</section>
<section class="compare"><h2>Compare locations</h2><p>Uses all search filters except Location. Counts can include overlapping records.</p>
<div class="filter-grid"><div><label for="compare-a">First location</label><select id="compare-a"></select></div><div><label for="compare-b">Second location</label><select id="compare-b"></select></div></div>
<div class="filter-grid"><div><label for="compare-dimension">Breakdown</label><select id="compare-dimension"><option value="category">Category</option><option value="stage">Reported stage</option></select></div>
<div><label for="compare-measure">Show</label><select id="compare-measure"><option value="count">Record count</option><option value="share">Share (%)</option></select></div></div>
<div id="comparison" aria-live="polite"></div><button id="compare-download" disabled type="button">Download comparison spreadsheet</button>
<p>Includes your search terms and filter settings. Review before sharing.</p></section><div class="rankings"><section><h2>Top locations</h2><div id="locations"></div></section><section><h2>Reported stages</h2><div id="stages"></div></section></div>
</details>
<details class="intel" id="town-updates"><summary>My town updates<span id="update-count"></span></summary><p>Check for new records and stage changes when you visit Search. Snapshots stay on this device.</p>
<div id="updates" role="status"></div><button id="snapshot" type="button">Start tracking</button> <button id="forget" type="button" hidden>Clear saved update history</button></details>
<section id="independent-results" hidden></section><p id="result-count" role="status">Loading records…</p><div id="results" class="grid"></div><p><button id="more" hidden>Show more results</button></p>
<p id="save-feedback" role="status"></p></div></div><script src="../my-towns.js" defer></script><script src="../favorites.js" defer></script><script src="search.js" defer></script>"""
    markup = page("Search developments", body, "../").replace("</head>",
        '<meta name="description" content="Search North Carolina municipal development records by town, project type and stage. Compare activity and follow changes in your towns.">'
        '<link rel="canonical" href="https://nextnearby.onrender.com/search/"></head>')
    (folder / "index.html").write_text(markup, encoding="utf-8")
    print("Search records:", len(rows))

if __name__ == "__main__":
    generate()
