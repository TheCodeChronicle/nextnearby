"""Build a local owner status report outside the public website."""
import argparse
import html
import json
from pathlib import Path
from collections import Counter
from research_queue import build
from validate_regions import validate, unique_object
from publish_search import collect
from publish_map import collect as collect_map
from monetization import load, preview

ROOT = Path(__file__).resolve().parent

def snapshot(root):
    catalog = json.loads((root/"regions.json").read_text(), object_pairs_hook=unique_object)
    errors = validate(catalog)
    if errors:
        raise ValueError("; ".join(errors))
    q = build(root)
    if q["errors"]:
        raise ValueError("Research input errors")
    rows = collect(root)
    mapped = collect_map(root)
    towns = {r["town"] for r in rows}
    commercial=load(root)
    return {"monetization":commercial,"regions":len(catalog["regions"]), "places":len(catalog["places"]),
            "municipal_records":len(rows), "research_records":q["record_count"],
            "mapped_records":len(mapped["records"]), "missing_coordinates":mapped["missing_or_invalid_coordinates"],
            "flags":q["flags"], "municipal_by_town":dict(Counter(r["town"] for r in rows)),
            "regional_status":[{"name":r["name"],"status":r["status"],"configured":len(r["place_ids"]),
                "places_with_municipal_records":sum(catalog["places"][p]["name"] in towns for p in r["place_ids"])}
                for r in catalog["regions"]]}

def report(data):
    def esc(v): return html.escape(str(v))
    metrics = "".join(f"<article><small>{esc(k.replace('_',' ').title())}</small><h2>{esc(v)}</h2></article>"
        for k,v in data.items() if isinstance(v,int))
    regions = "".join("<tr>"+"".join(f"<td>{esc(v)}</td>" for v in r.values())+"</tr>" for r in data["regional_status"])
    flags = "".join(f"<tr><td>{esc(k)}</td><td>{esc(v)}</td></tr>" for k,v in sorted(data["flags"].items(),key=lambda x:-x[1]))
    towns = "".join(f"<tr><td>{esc(k)}</td><td>{esc(v)}</td></tr>" for k,v in sorted(data["municipal_by_town"].items()))
    commercial=data.get("monetization")
    pricing=""
    if commercial:
        plans="".join(f"<tr><td>{esc(p['name'])}</td><td>${p['monthly_cents']/100:.2f}</td><td>{esc(', '.join(preview(commercial,p['id'])['features']))}</td></tr>" for p in commercial["plans"])
        packages="".join(f"<tr><td>{esc(p['id'].replace('_',' '))}</td><td>${p['monthly_cents']/100:.2f}</td></tr>" for p in commercial["sponsorships"])
        pricing=f"<section><h2>Commercial configuration — test mode</h2><p>Billing disabled. No public feature restrictions. Proposed pricing, not actual revenue.</p><h3>Memberships</h3><table>{plans}</table><h3>Sponsorship packages</h3><table>{packages}</table></section>"
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>NextNearby Command Center</title><style>
body{{background:#0c192b;color:#e4ecf5;font:16px/1.5 system-ui;margin:0}}main{{max-width:1100px;margin:auto;padding:20px}}h1{{color:#40d9b0}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px}}article{{background:#172b40;padding:16px;border-radius:12px}}h2{{margin:8px 0}}section{{overflow:auto;margin:24px 0}}table{{border-collapse:collapse;width:100%}}td,th{{text-align:left;padding:10px;border-bottom:1px solid #34485a}}small{{color:#b8c8d7}}
</style><main><h1>NextNearby. Command Center</h1><p>Local read-only snapshot · No publication or administrative actions. Counts include potentially overlapping records.</p><div class="grid">{metrics}</div>{pricing}<section><h2>Regional coverage</h2><table><thead><tr><th>Region</th><th>Status</th><th>Configured places</th><th>Places with municipal records</th></tr></thead><tbody>{regions}</tbody></table></section><section><h2>Research review flags</h2><p>Multiple flags may apply to one record.</p><table>{flags}</table></section><section><h2>Municipal record counts</h2><table>{towns}</table></section></main></html>"""

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    output=args.output.resolve()
    if output==ROOT or ROOT in output.parents:
        raise SystemExit("Output must be outside repository")
    output.write_text(report(snapshot(ROOT)),encoding="utf-8")
    print("Local read-only Command Center generated.")

if __name__=="__main__":
    main()
