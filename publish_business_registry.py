"""Separate business and development evidence directory; municipal counts unchanged."""
import json
from pathlib import Path
from datetime import date, datetime
from urllib.parse import urlsplit, urlencode
from zoneinfo import ZoneInfo
from html import escape
from verified_tenants import tenants
ROOT=Path(__file__).resolve().parent

LABELS = {"approved":"Site plan approved · opening unconfirmed", "under_review":"Under review · opening unconfirmed", "open":"Verified open", "announced":"Announced · opening not confirmed",
          "coming_soon":"Coming soon · timing subject to change",
          "proposed":"Proposal submitted · approval and opening unconfirmed"}


def project_listings(root, today):
    if not (root/"independent_businesses.json").exists():
        return {}
    return {(b["town"], b["project_key"]):b for b in collect(root,today) if b.get("project_key")}


def collect(root=ROOT,today=None):
    today=today or date.today()
    registry=json.loads((root/"verified_tenants.json").read_text())
    rows=[]
    seen=set()
    def add(b):
        if b["id"] in seen:raise ValueError("Duplicate business ID")
        seen.add(b["id"])
        rows.append(b)
    for town,applications in registry.items():
        for key in applications:
            project={"id":int(key[4:])} if key.startswith("oid:") else {"number":key}
            for b in tenants(town,project,today,root):
                add({**b,"town":town,"application":key,"match":"Municipal application"})
    for b in json.loads((root/"independent_businesses.json").read_text()):
        url=urlsplit(b["source"])
        age=(today-date.fromisoformat(b["verified"])).days
        if b["status"] not in LABELS or url.scheme!="https" or not url.hostname or url.username is not None:raise ValueError("Invalid evidence")
        if age<0:continue
        for field in ("coordinate_source","address_source","supporting_source"):
            if field in b:
                origin = urlsplit(b[field])
                if origin.scheme != "https" or not origin.hostname or origin.username is not None:
                    raise ValueError("Invalid location evidence")
        label = LABELS[b["status"]]
        match = "Shopping center only; application unconfirmed" if b.get("center") else "Independent business evidence"
        if b["status"] == "proposed":
            match = "City technical review submission" if b["town"]=="Sanford" else "Commercial proposal"
        add({**b,"review_due":age>90,"label":f"Last reported: {label} (review due)" if age>90 else label,"match":match})
    # Only the reviewed commercial site plans qualify. Read dates and status from the same
    # observation used by project search so later decisions cannot leave a stale label.
    county = root/"data"/"harnett-county"/"projects.json"
    if county.exists():
        for key, project in json.loads(county.read_text()).items():
            if project.get("source_adapter") != "harnett_gis" or project.get("group") != "business":
                continue
            status = project["status"].replace(" ","_")
            if status not in ("approved","under_review"):
                continue
            age = (today-date.fromisoformat(project["verified_on"])).days
            if age < 0:
                continue
            add(dict(id="hc-"+project["source_id"].lower(),town="Harnett County",
                     project_key=key,name=project["name"],source=project["link"],
                     verified=project["verified_on"],review_due=age>90,status=status,
                     label=LABELS[status]+(" (review due)" if age>90 else ""),
                     location=project["township"]+" Township · "+project["source_id"],
                     match="County site plan"))
    return sorted(rows,key=lambda b:(b["town"],b["name"]))

def developments(root=ROOT,today=None):
    today=today or date.today()
    rows=[]
    seen=set()
    for r in json.loads((root/"development_evidence.json").read_text()):
        url=urlsplit(r["source"])
        if r["id"] in seen or url.scheme!="https" or not url.hostname or url.username is not None:raise ValueError("Invalid development evidence")
        seen.add(r["id"])
        age=(today-date.fromisoformat(r["checked"])).days
        if age>=0:rows.append({**r,"review_due":age>90})
    return rows


STATUS = {"coming_soon": "Coming soon", "announced": "Announced", "open": "Open", "proposed": "Proposed", "under_review": "Under review", "approved": "Site plan approved"}


def business_preview(today, town=None):
    rows = [b for b in collect(today=today) if town is None or b["town"] == town]
    if not rows:
        return ""
    rows.sort(key=lambda b: (b["review_due"], list(STATUS).index(b["status"]), b["name"]))
    base = ("../" if town else "") + "business-verification/"
    target = base + ("?" + urlencode({"town": town}) if town else "")
    total = len(rows)
    if not town:
        # Keep the homepage compact and include each available status.
        highlights = []
        for status in STATUS:
            choices = [b for b in rows if b["status"] == status and not b["review_due"]]
            if choices:
                selected = {b["name"] for b in highlights}
                highlights.append(next((b for b in choices if b["name"] not in selected), choices[0]))
        rows = highlights
    cards = []
    for b in rows:
        label = "Review due" if b["review_due"] else STATUS[b["status"]]
        where = b["location"] if town else b["town"]
        cards.append(f'<a href="{base}#{escape(b["id"])}"><small>{label}</small>'
                     f'<strong>{escape(b["name"])}</strong><span>{escape(where)}</span></a>')
    return f"""<section class="business-preview"><style>
.business-preview{{margin:22px 0;overflow-wrap:anywhere}}
.business-preview h2{{font-size:20px;margin:0 0 8px}}
.business-preview .listing-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,195px),1fr));gap:10px;margin:12px 0}}
.listing-grid a{{display:grid;align-content:start;gap:4px;padding:14px;border:1px solid var(--line,#8794a6);border-radius:14px;background:var(--panel,transparent);text-decoration:none;color:inherit}}
.listing-grid small{{color:var(--brand,inherit);font-weight:750}}.listing-grid span{{font-size:13px}}
.listing-grid a:hover{{border-color:currentColor}}
</style><h2>New &amp; Upcoming Businesses</h2>
<a href="{escape(target)}">Browse all {total} {"business" if total == 1 else "businesses"} &rsaquo;</a>
<div class="listing-grid">{''.join(cards)}</div></section>"""


def wake_scope(root=ROOT):
    from municipal_directory import roster
    members = roster(root)["municipalities"].values()
    return {"Wake County"} | {name for name, _, _, counties in members if counties[0] == "Wake"}

FILTERS = """
<script>
(()=>{
 const get=id=>document.getElementById(id);
 const query=get("business-query"),town=get("business-town"),status=get("business-status");
 const inScope=card=>!town.value || (town.value==="wake-all" ? card.dataset.wake==="1" : card.dataset.town===town.value);
 const cards=[...document.querySelectorAll("#directory article")];
 const quick=[...document.querySelectorAll("#business-quick button")];
 const calendar=get("opening-calendar"),openingResults=get("opening-results");
 function renderOpeningCalendar(scoped){
  const months=["january","february","march","april","may","june","july","august","september","october","november","december"];
  const seasons={spring:[3,5],summer:[6,8],fall:[9,11],autumn:[9,11],winter:[12,12]};
  const targets=[];
  for(const card of scoped.filter(c=>c.dataset.status==="coming_soon")){
   const location=card.querySelector("p")?.textContent||"";
   const target=location.match(/(?:targeting|projected)\\s+((?:January|February|March|April|May|June|July|August|September|October|November|December|spring|summer|fall|autumn|winter)\\s+)?(20[0-9]{2})\\b/i);
   let label="Opening window not published",order=999999,last=null;
   if(target){
    const year=Number(target[2]),word=(target[1]||"").trim().toLowerCase(),month=months.indexOf(word)+1;
    label=(target[1]||"")+target[2];
    order=year*100+(month||seasons[word]?.[0]||1);
    if(word!=="winter"){const end=month||seasons[word]?.[1]||12;last=new Date(Date.UTC(year,end,0)).toISOString().slice(0,10);}
   }
   targets.push({card,label,order,last});
  }
  const dateParts=new Intl.DateTimeFormat("en-US",{timeZone:"America/New_York",year:"numeric",month:"2-digit",day:"2-digit"}).formatToParts(new Date());
  const part=k=>dateParts.find(p=>p.type===k).value,today=part("year")+"-"+part("month")+"-"+part("day");
  openingResults.replaceChildren();
  const add=(root,tag,value)=>{const node=document.createElement(tag);node.textContent=value;root.append(node);return node};
  targets.sort((a,b)=>a.order-b.order||a.card.querySelector("h2").textContent.localeCompare(b.card.querySelector("h2").textContent));
  get("opening-count").textContent=targets.filter(t=>t.order!==999999).length+" reported windows · "+targets.filter(t=>t.order===999999).length+" without a published window";
  if(!targets.length)add(openingResults,"p","No current coming-soon records match your location and search.");
  for(const item of targets){
   const article=add(openingResults,"article",""),card=item.card;
   add(article,"strong",item.last&&item.last<today?"Past target · recheck needed":item.label);
   if(item.last&&item.last<today)add(article,"p","Previous target: "+item.label);
   add(article,"h3",card.querySelector("h2").textContent);
   add(article,"p",card.dataset.town);
   const evidence=card.querySelector("a");
   if(evidence&&evidence.protocol==="https:"){const source=add(article,"a","View source");source.href=evidence.href;source.rel="noopener";}
   const link=add(article,"a","View business record");link.href="#"+encodeURIComponent(card.id);link.style.display="block";
   link.addEventListener("click",()=>{status.value="coming_soon";filter(true);});
  }
 }
 const matchStatus=(actual,selected)=>!selected||(selected==="planning"?["proposed","under_review","approved"].includes(actual):actual===selected);
 for(const button of quick)button.addEventListener("click",()=>{status.value=button.dataset.filter;filter(true);});
 const params=new URLSearchParams(location.search);
 for(const c of [query,town,status]){
  c.value=params.get(c.name)||"";
  if(c.selectedIndex===-1)c.selectedIndex=0;
  c.addEventListener("input",()=>filter(true));
 }
 function filter(update){
  get("wake-context").hidden=town.value!=="wake-all";
  const terms=query.value.trim().toLowerCase().split(/\\s+/).filter(Boolean);
  const scoped=cards.filter(card=>inScope(card)&&terms.every(t=>card.dataset.key.toLowerCase().includes(t)));
  const scopeSet=new Set(scoped);
  for(const button of quick){
   const value=button.dataset.filter;
   button.querySelector("span").textContent=scoped.filter(card=>matchStatus(card.dataset.status,value)).length.toLocaleString();
   button.setAttribute("aria-pressed",String(status.value===value));
  }
  renderOpeningCalendar(scoped);
  get("business-scope").textContent=(town.options[town.selectedIndex]?.textContent||"All locations")+" · "+scoped.length+" matching records before status filter";
  let n=0;
  for(const card of cards){
   card.hidden=!scopeSet.has(card)||!matchStatus(card.dataset.status,status.value);
   if(!card.hidden)n++;
  }
  const updates=[...document.querySelectorAll("#development-updates article")];
  for(const card of updates)card.hidden=!inScope(card)||!!status.value||!terms.every(t=>card.textContent.toLowerCase().includes(t));
  get("development-updates").hidden=!updates.some(card=>!card.hidden);
  get("business-count").textContent=n?n+" of "+cards.length+" businesses":get("development-updates").hidden?"No matches. Try another town or clear filters.":"No business matches. See development updates below.";
  if(update){
   const p=new URLSearchParams();
   for(const c of [query,town,status])if(c.value)p.set(c.name,c.value);
   history.replaceState(null,"",location.pathname+(p.size?"?"+p:""));
  }
 }
 get("business-clear").onclick=()=>{query.value=town.value=status.value="";filter(true);};
 filter(false);
})();
</script>"""


def track_transitions(rows, previous, today):
    """Compare published observations by stable location ID, never by chain name."""
    old = {row["id"]: row for row in previous}
    for row in rows:
        prior = old.get(row["id"])
        history = list(prior.get("status_history", [])) if prior else []
        if prior and prior["status"] != row["status"]:
            history.append({"date": today.isoformat(), "previous_stage": prior["status"],
                            "stage": row["status"], "event": "Recorded status changed"})
        row["status_history"] = history


def generate(root=ROOT):
    from publish_regions import page
    today = datetime.now(ZoneInfo("America/New_York")).date()
    rows, dev = collect(root, today), developments(root, today)
    out = root/"docs"/"business-verification"
    out.mkdir(parents=True, exist_ok=True)
    registry = out / "registry.json"
    previous = json.loads(registry.read_text(encoding="utf-8")) if registry.exists() else {}
    track_transitions(rows, previous.get("businesses", []), today)
    track_transitions(dev, previous.get("developments", []), today)
    from business_categories import listing_tags
    (out/"categories.json").write_text(json.dumps({r["id"]:listing_tags(r) for r in rows},sort_keys=True,indent=2)+"\n",encoding="utf-8")
    (out/"registry.json").write_text(json.dumps({"businesses": rows, "developments": dev},
                                                ensure_ascii=False, indent=2), encoding="utf-8")
    e = escape
    wake_towns = wake_scope(root)
    places = '<option value="wake-all">Wake area · primary municipalities</option>' + "".join(f'<option>{e(t)}</option>' for t in sorted({r["town"] for r in rows}))
    options = "".join(f'<option value="{key}">{label}</option>' for key,label in STATUS.items())
    options += '<option value="planning">Planning &amp; review</option><option value="review_due">Review due</option>'
    body = f"""<style>#directory article[hidden],#development-updates[hidden],#development-updates article[hidden]{{display:none!important}}#directory article{{scroll-margin-top:90px}}#directory article:target{{outline:3px solid var(--brand)}}
#directory strong{{color:var(--brand);font-size:14px}}#directory h2{{margin-top:6px}}
#business-query{{width:100%;min-width:0}}#business-controls{{display:flex;align-items:end;gap:10px;flex-wrap:wrap}}
#business-controls select{{display:block;max-width:100%}}#business-quick{{grid-template-columns:repeat(auto-fit,minmax(min(100%,145px),1fr));gap:8px}}#business-quick button{{border:1px solid var(--line,#9ba9a7);border-radius:12px;padding:12px;text-align:left;background:var(--panel,transparent);color:inherit;font:inherit;cursor:pointer}}#business-quick button[aria-pressed=true]{{outline:2px solid var(--brand,#008578);outline-offset:-2px;font-weight:700}}#business-quick span{{display:block;font-size:1.35rem;font-weight:750}}#business-overview{{margin:20px 0}}</style>
<p>Search proposals, site plans, tenant announcements and reported openings. Each status reflects the source on the date shown. An announcement does not confirm an opening.</p>
<p><a href="../search/?openings=1">Town-reported openings</a> · <a href="?town=wake-all">Wake County area</a> · <a href="https://services1.arcgis.com/a7CWfuGP5ZnLYE7I/arcgis/rest/services/SUBDIV_APP/FeatureServer">Wake subdivision GIS</a> · <a href="../announcement-leads/">Announcement leads</a></p>
<p id="wake-context" hidden>Includes the 12 municipalities with Wake as their primary county. Some locations cross county lines. <a href="../counties/wake/">See all 15 municipalities</a> · <a href="../county-leads/wake/">County commercial permits</a></p>
<section id="business-overview" aria-labelledby="business-overview-title"><h2 id="business-overview-title">What's coming to your community?</h2><p>Choose a category to explore source-linked business records. Counts reflect the selected location and search, not a forecast of openings.</p><div id="business-quick" class="grid"><button type="button" data-filter="" aria-pressed="true">All records <span></span></button><button type="button" data-filter="coming_soon" aria-pressed="false">Coming soon <span></span></button><button type="button" data-filter="announced" aria-pressed="false">Announced <span></span></button><button type="button" data-filter="open" aria-pressed="false">Verified open <span></span></button><button type="button" data-filter="planning" aria-pressed="false">Planning &amp; review <span></span></button><button type="button" data-filter="review_due" aria-pressed="false">Review due <span></span></button></div><p id="business-scope" role="status"></p></section>
<label for="business-query">Business, development, address or shopping center</label><input id="business-query" name="q" type="search" placeholder="Try Gold Leaf Crossing">
<div id="business-controls"><label>Location<select id="business-town" name="town"><option value="">All locations</option>{places}</select></label>
<label>Status<select id="business-status" name="status"><option value="">All statuses</option>{options}</select></label>
<button id="business-clear">Clear filters</button></div>
<details id="opening-calendar"><summary>Upcoming opening calendar</summary><p>Source-reported targets only. A month, season or year is not a confirmed opening day. Past targets require a new source check, and undated listings remain separate.</p><p id="opening-count" role="status"></p><div class="grid" id="opening-results"></div></details>
<p id="business-count" role="status">{len(rows)} businesses</p><div class="grid" id="directory">"""
    # Link to a project only when that project actually has a map marker.
    mapped = {}
    path = root/"docs"/"map"/"projects.json"
    if path.exists():
        data = json.loads(path.read_text())
        for project in data["records"] + data.get("business_locations", []):
            for tenant in project.get("businesses", []):
                mapped[tenant["id"]] = project["name"]
    for b in sorted(rows, key=lambda b:(b["review_due"],list(STATUS).index(b["status"]))):
        town, name = b["town"], b["name"]
        location = " · ".join(filter(None,[b.get("center"), b["location"]]))
        project = mapped.get(b["id"], "")
        key = " ".join([name,town,location,project])
        link = ""
        if project:
            params = e(urlencode({"town":town,"q":name}))
            link = f' · <a href="../map/?{params}">View map</a>'
            if b.get("site"):
                link += ' · Shared site, exact unit unconfirmed'
            if b.get("address_source"):
                link += f' · <a href="{e(b["address_source"])}">Address evidence</a>'
            if b.get("coordinate_source"):
                link += f' · <a href="{e(b["coordinate_source"])}">Location checked {e(b["location_checked"])}</a>' 
        if b.get("supporting_source"):
            link += f' · <a href="{e(b["supporting_source"])}" rel="noopener">Supporting source</a>'
        status = "review_due" if b["review_due"] else b["status"]
        body += f"""<article id="{e(b['id'])}" data-wake="{int(town in wake_towns)}" data-town="{e(town)}" data-status="{status}" data-key="{e(key)}">
<strong>{e(b['label'])}</strong><h2>{e(name)}</h2><b>{e(town)}</b><p>{e(location)}</p>
<p>{e(b['match'])} · Checked {e(b['verified'])}</p>
<a href="{e(b['source'])}" rel="noopener">View source</a>{link}</article>"""
    body += '</div><section id="development-updates"><h2>Development updates</h2><p>These updates cover entire developments. Individual tenant openings may differ.</p><div class="grid">'
    for d in dev:
        body += f'<article data-wake="{int(d["town"] in wake_towns)}" data-town="{e(d["town"])}"><h2>{e(d["name"])}</h2><p>{e(d["town"])} · {e(d["status"])} {"(review due)" if d["review_due"] else ""}</p><a href="{e(d["source"])}">Source checked {e(d["checked"])}</a></article>'
    (out/"index.html").write_text(page("New & Upcoming Businesses",body+"</div></section>"+FILTERS,"../"),encoding="utf-8")


if __name__ == "__main__":
    generate()
