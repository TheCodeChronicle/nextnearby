"""Generate public regional directories from the validated catalog."""
import html
import json
from pathlib import Path
from validate_regions import validate, unique_object

ROOT = Path(__file__).resolve().parent
def esc(value):
    return html.escape(str(value), quote=True)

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
    options = []
    for region in sorted(catalog["regions"], key=lambda r: (r["status"] != "active", r.get("priority") != "high", r["name"])):
        rid = region["id"]
        status = "Active edition" if region["status"] == "active" else "Expansion planned"
        cards = []
        for pid in sorted(region["place_ids"], key=lambda p: catalog["places"][p]["name"]):
            place = catalog["places"][pid]
            slug = towns.get(place["name"].casefold())
            label = esc(place["name"])
            counties = esc(", ".join(place["counties"]))
            link = f'<a href="../../{esc(slug)}/">View existing town records</a>' if slug else '<span>Research integration pending</span>'
            cards.append(f'<article data-search="{esc(place["name"] + " " + ", ".join(place["counties"]))}"><h2>{label}</h2><p>{counties} County coverage</p>{link}</article>')
        folder = output / rid
        folder.mkdir(exist_ok=True)
        (folder / "index.html").write_text(page(region["name"], f'<p>{status}. Existing shared town pages may have incomplete coverage.</p><label for="query">Find a town or county</label><input id="query" type="search"><p id="count" role="status"></p><div class="grid">{"".join(cards)}</div>', "../../"), encoding="utf-8")
        options.append(f'<article><h2><a href="{esc(rid)}/">{esc(region["name"])}</a></h2><p>{status} · {len(cards)} designated locations</p></article>')
    (output / "index.html").write_text(page("Explore North Carolina", '<p>Choose your region. Planned markets do not yet have full research coverage.</p><div class="grid">' + "".join(options) + "</div>", "../"), encoding="utf-8")

def page(title, body, base):
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>NextNearby | {esc(title)}</title><link rel="icon" href="{base}nextnearby-icon-v2.svg"><style>
*{{box-sizing:border-box}}body{{font:16px/1.5 system-ui,sans-serif;margin:0;background:#f4f7fa;color:#0c192b}}main{{max-width:1100px;margin:auto;padding:20px}}header{{background:#0c192b;color:white;padding:24px;border-radius:20px}}header a{{color:#40d9b0;font-weight:800;text-decoration:none;font-size:24px}}h1{{margin-bottom:0}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr));gap:12px}}article{{background:white;border:1px solid #d9e2eb;border-radius:14px;padding:18px}}article[hidden]{{display:none}}h2{{font-size:19px;margin:0}}a{{color:#08735e}}input{{display:block;width:100%;padding:14px;border:1px solid #8495a5;border-radius:10px;font:inherit}}footer{{margin-top:24px}}a:focus-visible,input:focus-visible{{outline:3px solid #08735e;outline-offset:3px}}
</style></head><body><main><header><a href="{base}">NextNearby.</a><h1>{esc(title)}</h1><p>Discover what's next, nearby.</p></header>{body}<footer><a href="{base}regions/">All regions</a> · <a href="{base}">Triangle homepage</a><p>Editorial service areas; public records may be incomplete.</p></footer></main><script>
const input=document.getElementById('query');if(input){{const cards=[...document.querySelectorAll('[data-search]')];function filter(){{let n=0;cards.forEach(c=>{{c.hidden=!c.dataset.search.toLowerCase().includes(input.value.trim().toLowerCase());if(!c.hidden)n++;}});document.getElementById('count').textContent=n+' matching locations';}}input.addEventListener('input',filter);filter();}}
</script></body></html>"""

if __name__ == "__main__":
    generate()
