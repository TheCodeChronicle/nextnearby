"""Publish searchable municipal project summaries, excluding supplemental research."""
import json
import hashlib
from datetime import date
from opening_reviews import load_reviews, evidence
from pathlib import Path
import render
from business_evidence import opening_label
from publish_regions import page
from business_categories import tags, CATEGORIES

ROOT = Path(__file__).resolve().parent

def collect(root):
    rows = []
    reviews = load_reviews(root)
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
            rows.append(dict(id=hashlib.sha256((slug+"\\0"+str(key)).encode()).hexdigest()[:32], name=p["name"], town=town["name"], county=town.get("county", ""),
                             slug=slug, group=group, business_categories=tags(p, group), stage=render.effective_status(p) or "unknown",
                             description=p.get("description") or "",
                             opening=opening_label(p) if group == "business" else "",
                             kind="Municipal development record"))
            rows[-1].update(evidence(reviews, rows[-1], p, date.today()))
    return sorted(rows, key=lambda r: (r["name"].casefold(), r["town"]))

def generate(root=ROOT):
    folder = root / "docs" / "search"
    folder.mkdir(parents=True, exist_ok=True)
    rows = collect(root)
    (folder / "projects.json").write_text(json.dumps(rows, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    options = "".join(f'<option value="{key}">{label}</option>' for key,label in CATEGORIES.items())
    body = """<p>Search municipal development records across available towns. Project completion does not establish a business opening. Results may overlap.</p>
<label for="project-query">Business, project, address or town</label><input id="project-query" type="search" placeholder="Search projects">
<div class="filter-grid"><div><label for="category">Category</label> <select id="category"><option value="">All categories</option><option value="business">Business</option><option value="homes">Housing</option><option value="other">Other</option></select></div><div><label for="town">Location</label> <select id="town"><option value="">All locations</option></select></div></div>
<label for="business-category">Business type (inferred from project title)</label><select id="business-category"><option value="">All business types</option>""" + options + """</select><p class="muted">Business categories are discovery tags, not verified tenants or openings.</p>
<div class="filter-grid"><div><label for="stage-filter">Reported stage</label><select id="stage-filter"><option value="">All stages</option></select></div>
<div><label for="reset-filters">Search controls</label><button type="button" id="reset-filters">Clear filters</button></div></div>
<p><label class="following-filter"><input type="checkbox" id="following-only"> Only show my towns</label></p><details class="intel" id="watches"><summary>Saved search alerts<span id="watch-count"></span></summary>
<p>Save up to 10 searches on this device. Check here on your next visit for new matches and stage changes. One record can appear in multiple alerts.</p>
<button type="button" id="save-watch">Track current search</button><p role="status" id="watch-note"></p><div id="watch-list"></div>
</details><details class="intel" id="intel"><summary>NextNearby Intelligence</summary>
<p>Record counts reflect your search filters. Coverage varies by source. Records may overlap.</p>
<div id="metrics"></div>
<section class="compare"><h2>Compare locations</h2><p>Uses all search filters except Location. Counts can include overlapping records.</p>
<div class="filter-grid"><div><label for="compare-a">First location</label><select id="compare-a"></select></div><div><label for="compare-b">Second location</label><select id="compare-b"></select></div></div>
<div class="filter-grid"><div><label for="compare-dimension">Breakdown</label><select id="compare-dimension"><option value="category">Category</option><option value="stage">Reported stage</option></select></div>
<div><label for="compare-measure">Show</label><select id="compare-measure"><option value="count">Record count</option><option value="share">Share (%)</option></select></div></div>
<div id="comparison" aria-live="polite"></div><button id="compare-download" disabled type="button">Download comparison CSV</button>
<p>Includes your search terms and filter settings. Review before sharing.</p></section><div class="rankings"><section><h2>Top locations</h2><div id="locations"></div></section><section><h2>Reported stages</h2><div id="stages"></div></section></div>
</details>
<details class="intel"><summary>My town updates<span id="update-count"></span></summary><p>Check for new records and stage changes when you visit Search. Snapshots stay on this device.</p>
<div id="updates" role="status"></div><button id="snapshot" type="button">Start tracking</button> <button id="forget" type="button" hidden>Clear snapshot</button></details>
<p id="result-count" role="status">Loading records…</p><div id="results" class="grid"></div><p><button id="more" hidden>Show more results</button></p>
<p id="save-feedback" role="status"></p><script src="../my-towns.js" defer></script><script src="../favorites.js" defer></script><script src="search.js" defer></script>"""
    markup = page("Search developments", body, "../").replace("</head>",
        '<meta name="description" content="Search North Carolina municipal development records by town, project type and stage. Compare activity and follow changes in your towns.">'
        '<link rel="canonical" href="https://thecodechronicle.github.io/wake-watch/search/"></head>')
    (folder / "index.html").write_text(markup, encoding="utf-8")
    print("Search records:", len(rows))

if __name__ == "__main__":
    generate()
