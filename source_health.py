"""Generate a public source coverage report from recorded scraper outcomes."""
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import render

ROOT = Path(__file__).resolve().parent
LABELS = {"review":"Review needed","available":"Available", "empty_source":"No qualifying records", "source_error":"Source error", "not_connected":"Not connected", "unknown":"Not verified"}
def main():
    today = datetime.now(ZoneInfo("America/New_York")).date()
    rows = []
    for path in sorted((ROOT/"towns").glob("*.json")):
        town = json.loads(path.read_text())
        slug = town["slug"]
        state_path = ROOT/"data"/slug/"state.json"
        state = json.loads(state_path.read_text()) if state_path.exists() else {}
        ag = town["agendas"]
        if ag["type"] != "minutes_archive":
            if ag["type"] == "none":
                outcome = "not_connected"
            elif state.get("agenda_errors"):
                outcome = "source_error"
            elif state.get("agenda_date_reviews") or state.get("agenda_archive_review"):
                outcome = "review"
            elif state.get("agenda_result_count"):
                outcome = "available"
            else:
                outcome = "empty_source" if state.get("agenda_checked") else "unknown"
            rows.append(dict(area=town["name"],source="Agenda links" if town.get("display",{}).get("agenda_links_only") else "Meeting agendas",
                             status=outcome,url="../"+slug+"/#agendas",checked=state.get("agenda_checked"),
                             last_success=state.get("agenda_success"),count=state.get("agenda_result_count"),
                             failures=state.get("agenda_errors",0),indexes=state.get("agenda_index_failures",[]),
                             archive_gaps=state.get("agenda_archive_gaps",[]),
                             access_denials=state.get("agenda_access_denials",{})))
            if state.get("agenda_date_reviews"):
                rows[-1]["issues"] = [f'{len(state["agenda_date_reviews"])} agenda date discrepancies need review. Saved dates retained.']
            if state.get("agenda_archive_review"):
                rows[-1].setdefault("issues", []).extend(state["agenda_archive_review"])
        if slug == "durham" and ag["type"] != "minutes_archive":
            rows[-1]["deferred_requests"] = state.get("agenda_deferred_requests", 0)
            coverage = state.get("durham_source_coverage")
            if isinstance(coverage, dict):
                rows[-1]["durham_coverage"] = coverage
        for kind, key in (("Development map","project_coverage"),("Permit supplement","permit_coverage"),("Plan supplement","supplement_coverage"),("Meeting minutes index","minutes_coverage")):
            if kind != "Development map" and key not in state:
                continue
            if key=="supplement_coverage" and town.get("county")=="Harnett":
                kind="County application status and boundaries"
            row={"area":town["name"],"source":kind,"status":state.get(key,"unknown"),"url":"../"+slug+"/"}
            if slug=="durham" and key=="minutes_coverage" and row["status"]=="source_error":
                # Board pages carry both agenda and minutes links. Report the shared dependency.
                row["issues"]=["One or more board indexes unavailable. Saved minutes retained."]
                if state.get("minutes_checked")==state.get("agenda_checked") and state.get("agenda_access_denials"):
                    row["access_denials"]=state["agenda_access_denials"]
            if key=="minutes_coverage" and state.get("minutes_archive_review"):
                row["issues"] = state["minutes_archive_review"]
            if key=="project_coverage" and state.get("project_conflicts"):
                row["issues"]=state["project_conflicts"]
            prefix=key.removesuffix("_coverage")
            row["checked"]=state.get(prefix+"_checked")
            row["last_success"]=state.get(prefix+"_success")
            if key=="supplement_coverage" and town.get("county")=="Harnett":
                row["pending_review_count"]=state.get("supplement_pending_review",0)
                row["pending_case_ids"]=state.get("supplement_pending_case_ids",[])
            if kind=="Development map" and row["status"]=="not_connected":
                supplements={
                    "Durham":[("durham-region","Combined city/county planning")],
                    "Johnston":[("johnston","County commercial permits")],
                    "Harnett":[("harnett","County permits"),("harnett-projects","County planning projects")],
                    "Orange":[("orange","County development leads")]
                }
                row["alternatives"]=[]
                if town.get("county")=="Cumberland":
                    from county_permit_summary import covers
                    county_cache=ROOT/"data/county-leads/cumberland.json"
                    if county_cache.exists() and covers(json.loads(county_cache.read_text()),town["name"],today):
                        row["alternatives"].append({"label":"County permit application counts by jurisdiction","url":"../county-leads/cumberland/","status":"available"})
                for county_slug,label in supplements.get(town.get("county"),[]):
                    cache=ROOT/"data"/"county-leads"/(county_slug+".json")
                    if cache.exists():
                        outcome=json.loads(cache.read_text())
                        row["alternatives"].append({"label":label,"url":"../county-leads/"+county_slug+"/","status":outcome.get("coverage","unknown")})
            rows.append(row)
    for slug,name in (("wake","Wake County permits"),("harnett","Harnett County permits"),("harnett-projects","Harnett County planning projects"),("orange","Orange County"),("durham-region","Durham City and County"),("johnston","Johnston County")):
        path = ROOT/"data"/"county-leads"/(slug+".json")
        d = json.loads(path.read_text()) if path.exists() else {}
        rows.append({"area":name,"source":"County development leads","status":d.get("coverage","unknown"),"checked":d.get("checked"),"last_success":d.get("last_success"),"url":"../county-leads/"+slug+"/"})
    permit_file=ROOT/"data/county-leads/cumberland.json"
    if permit_file.exists():
        permit=json.loads(permit_file.read_text())
        rows.append(dict(area="Cumberland County",source="Permit application counts",status=permit["coverage"] if permit.get("checked")==today.isoformat() else "review",url="../county-leads/cumberland/",checked=permit.get("checked"),last_success=permit.get("last_success")))
    announcement_path = ROOT/"data"/"announcement-leads.json"
    if announcement_path.exists():
        announcement = json.loads(announcement_path.read_text())
        for name, outcome in announcement.get("sources",{}).items():
            rows.append({"area":name,"source":"Announcement RSS","checked":outcome.get("checked"),"last_success":outcome.get("last_success"),"status":outcome.get("status","unknown"),"url":"../announcement-leads/","manual_url":outcome.get("manual_url"),"count":outcome.get("count")})
    addresses = ROOT/"data"/"addressnc-health.json"
    if addresses.exists():
        report = json.loads(addresses.read_text())
        rows.append(dict(area="AddressNC", source="Reviewed map locations",url="../map/", **report))
    target = ROOT/"docs"/"source-health"
    target.mkdir(parents=True,exist_ok=True)
    counts = {k:sum(r["status"]==k for r in rows) for k in LABELS}
    (target/"status.json").write_text(json.dumps({"generated":today.isoformat(),"counts":counts,"sources":rows},indent=2))
    cards = "".join(f'<div class="stat"><b>{n}</b><span>{render.esc(LABELS[k])}</span></div>' for k,n in counts.items())
    def alternatives(r):
        manual = f'<p class="sub"><a href="{render.esc(r["manual_url"])}">Manual source review</a></p>' if r.get("manual_url") else ""
        if r.get("checked"):
            manual += '<p class="sub">Checked '+render.esc(r["checked"])+' · Last success '+render.esc(r.get("last_success") or "unknown")+'</p>'
        if r.get("pending_review_count"):
            manual += '<p class="sub">'+str(int(r["pending_review_count"]))+' county application candidates need review before municipal publication.</p>'
        if r.get("failures"):
            manual += f'<p class="sub">{r["failures"]} retrieval errors. Check the meeting archive.</p>'
        if r.get("access_denials"):
            manual += '<p class="sub">Source access limited · '+render.esc(", ".join(host+" HTTP "+str(code) for host,code in r["access_denials"].items()))+'. Cached records retained; automated requests stopped for the affected host.</p>'
        coverage = r.get("durham_coverage")
        if coverage:
            parts = ["City Council: " + coverage.get("council", "unknown")]
            parts += [name + ": " + status for name, status in coverage.get("boards", {}).items()]
            manual += '<p class="sub">Durham index coverage · '+render.esc("; ".join(parts))+'</p>'
            manual += '<p class="sub">Minutes: '+render.esc(LABELS.get(coverage.get("minutes"),"Not verified"))+' · Cached minutes: '+str(int(coverage.get("cached_minutes",0)))+'</p>'
            if coverage.get("council") == "available" and any(v == "unavailable" for v in coverage.get("boards", {}).values()):
                manual += '<p class="sub">Partial coverage: City Council remains available; some planning board indexes could not be checked. Existing records are retained.</p>'
            manual += '<p class="sub"><a href="https://www.durhamnc.gov/AgendaCenter">Official agenda and minutes archive (manual review)</a> · <a href="https://www.durhamnc.gov/411/Planning-Public-Notification-Service">Official planning notifications</a>. These links do not establish automated access or complete coverage.</p>'
        if r.get("deferred_requests"):
            manual += '<p class="sub">Requests skipped after an access restriction · '+str(int(r["deferred_requests"]))+'</p>'
        if r.get("indexes"):
            manual += '<p class="sub">Unavailable indexes · '+render.esc(", ".join(r["indexes"]))+'</p>'
        for gap in r.get("archive_gaps",[]):
            manual += f'<p class="sub">Missing agenda for {render.esc(gap["date"])} · <a href="{render.esc(gap["minutes"])}">Minutes available</a></p>'
        if r.get("issues"):
            manual += '<p class="sub">Record review needed for '+render.esc(", ".join(r["issues"]))+'</p>'
        return manual+"".join(f'<p class="sub"><a href="{render.esc(a["url"])}">{render.esc(a["label"])}</a> · {render.esc(LABELS.get(a["status"],a["status"]))} (regional supplement, not municipal coverage)</p>' for a in r.get("alternatives",[]))
    body = "".join(f'<tr><td><a href="{render.esc(r["url"])}">{render.esc(r["area"])}</a></td><td>{render.esc(r["source"])}</td><td>{render.esc(LABELS.get(r["status"],r["status"]))}{alternatives(r)}</td></tr>' for r in rows)
    (target/"index.html").write_text(f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Source coverage</title><style>{render.CSS} table{{width:100%;border-collapse:collapse;font-size:.9rem}} td,th{{padding:12px 6px;text-align:left;border-bottom:1px solid var(--line)}} </style></head><body><div class="wrap"><header><p><a href="../">Home</a></p><h1>Source coverage</h1><p class="lede">Latest recorded scraper outcomes. Available means a source returned qualifying records, not complete coverage. Cached records may remain visible after a source error. This report is generated from recorded outcomes, not a real-time uptime check.</p><p>Report generated {today.isoformat()}.</p><div class="stats">{cards}</div></header><table><thead><tr><th>Area</th><th>Source</th><th>Last recorded outcome</th></tr></thead><tbody>{body}</tbody></table></div></body></html>""")
    if counts.get("source_error"):
        print(f"::warning title=NextNearby source coverage::{counts['source_error']} source checks failed. Review the source coverage report before interpreting missing records.")
    print("Source coverage:",counts)
if __name__ == "__main__":
    main()
