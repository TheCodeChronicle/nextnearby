"""Publish county-level API leads separately from municipal projects."""
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import public_api
from johnston_permits import fetch_johnston
import render
from source_retry import retry_source

ROOT = Path(__file__).resolve().parent
SOURCES = {"wake": ("Wake County", public_api.fetch_wake_county), "harnett-projects": ("Harnett County planning projects", public_api.fetch_harnett_projects), "johnston": ("Johnston County", fetch_johnston), "durham-region": ("Durham City and County", public_api.fetch_durham_region), "harnett": ("Harnett County", public_api.fetch_harnett_permits), "orange": ("Orange County", lambda today: public_api.fetch_orange_projects())}

def main():
    today = datetime.now(ZoneInfo("America/New_York")).date()
    import county_permit_summary
    county_permit_summary.publish(ROOT,today,render.CSS)
    for slug, (name, fetch) in SOURCES.items():
        path = ROOT / "data" / "county-leads" / (slug+".json")
        path.parent.mkdir(parents=True,exist_ok=True)
        old = json.loads(path.read_text()) if path.exists() else {"projects":{}}
        try:
            rows, attempts = retry_source(fetch, today)
            if not isinstance(rows, list):
                raise ValueError("Invalid county source response")
            projects, _ = public_api.merge_preserving(old.get("projects",{}),rows,today)
            result = {"projects":projects,"coverage":"available" if rows else "empty_source","last_success":today.isoformat(),"checked":today.isoformat(),"attempts":attempts}
        except Exception as e:
            print(f"{name}: source error: {e}")
            result = {**old,"coverage":"source_error","checked":today.isoformat(),"cached_records":len(old.get("projects",{}))}
        path.write_text(json.dumps(result,indent=2,sort_keys=True))
        output = ROOT / "docs" / "county-leads" / slug / "index.html"
        output.parent.mkdir(parents=True,exist_ok=True)
        section = render.dev_section("county-leads","Commercial development leads","County-level records; municipal jurisdiction and business opening are not verified.",list(result["projects"].values()),today) if result["projects"] else "<p>No qualifying records in the current cache.</p>"
        links = '<p><a href="../../counties/wake/">Wake County directory</a> · <a href="../../business-verification/?town=wake-all">Wake area businesses</a></p>' if slug == "wake" else ""
        output.write_text(f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{name} development leads</title><style>{render.CSS}</style></head><body><div class="wrap"><header><p><a href="../../">Home</a></p><h1>{name} development leads</h1>{links}<p class="lede">Official county records, not confirmed business openings. Records are not assigned to towns without verified jurisdiction.</p><p>Source status: {render.esc(result["coverage"])}. Last successful retrieval: {render.esc(result.get("last_success","Not yet verified"))}.</p></header>{section}</div><script>{render.JS}</script></body></html>""")
        print(f"{name} county publication: {len(result['projects'])} cached records; {result['coverage']}")

if __name__ == "__main__":
    main()
