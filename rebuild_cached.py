"""Regenerate published pages from cached public records, without network requests."""
import json
from datetime import date
from pathlib import Path
import render

ROOT = Path(__file__).resolve().parent

def main():
    today = date.today()
    summaries = []
    for path in sorted((ROOT / "towns").glob("*.json")):
        town = json.loads(path.read_text())
        slug = town["slug"]
        data = ROOT / "data" / slug
        state = json.loads((data / "state.json").read_text())
        state["projects"] = json.loads((data / "projects.json").read_text())
        state.setdefault("project_coverage", "not_connected" if town["projects"]["type"] == "none" else "unknown")
        render.set_town(town["name"], town.get("display"))
        summary = json.loads((data / "summary.json").read_text())
        biz = [p for p in state["projects"].values() if render.project_group(p) == "business"]
        summary["business"] = len(biz)
        summary["project_total"] = len(state["projects"])
        summary["building"] = sum(render.effective_status(p) == "under construction" for p in biz)
        summary["commercial_leads"] = len(render.commercial_agenda_leads(state, today))
        summary["project_coverage"] = state["project_coverage"]
        (data / "summary.json").write_text(json.dumps(summary, indent=2))
        (ROOT / "docs" / slug).mkdir(parents=True, exist_ok=True)
        (ROOT / "docs" / slug / "index.html").write_text(render.render_page(state, today))
        summaries.append(dict(summary, county=town.get("county", "Wake")))
        print(slug, summary["commercial_leads"], summary["project_coverage"])
    (ROOT / "docs" / "index.html").write_text(render.render_index(summaries, today))

if __name__ == "__main__":
    main()
