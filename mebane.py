"""City public view. The older Development_Parcels service is historical."""
import re
from probe_expansion_apis import request
from public_api import EXCLUDED

LAYER = "https://services8.arcgis.com/pqfZyBvxpstAt1gO/ArcGIS/rest/services/Developments_(Public_View)/FeatureServer/1"
COUNCIL = "https://cityofmebanenc.gov/council-meetings/"
FIELDS = "OBJECTID,Category,Name,Units,CaseNumber,Approved_Date,Statue"
STAGES = {"Under Construction":"Under construction","Completed":"Completed",
          "Preliminary Plan Approved":"Approved","Construction Drawings Approved":"Approved"}


def projects(today, fetch=request):
    data = fetch(LAYER+"/query",dict(f="json",where="1=1",returnGeometry="false",
                  returnCentroid="true",outSR=4326,outFields=FIELDS))
    if data.get("exceededTransferLimit") or not data.get("features"):
        raise ValueError("Mebane public view incomplete")
    groups = {}
    seen = set()
    for feature in data["features"]:
        a = feature["attributes"]
        oid = a["OBJECTID"]
        if oid in seen or not isinstance(oid,int):
            raise ValueError("Repeated or invalid Mebane object")
        seen.add(oid)
        name = " ".join((a["Name"] or "").split())
        if not name or EXCLUDED.search(name) or name.lower()=="abc store":
            continue
        case = (a["CaseNumber"] or "").strip()
        if case.upper()=="N/A":
            case = ""
        groups.setdefault((name,case),[]).append(feature)
    result = []
    for (name,case), parts in sorted(groups.items()):
        parts.sort(key=lambda f:f["attributes"]["OBJECTID"])
        phases = []
        statuses = set()
        uses = set()
        ids = []
        for part in parts:
            a = part["attributes"]
            ids.append(str(a["OBJECTID"]))
            kind = a["Category"]
            if kind not in ("New Residential","New Commercial","New Industrial","Proposed Residential"):
                raise ValueError("Unrecognized land use")
            uses.add(kind)
            raw = a["Statue"]
            stage = STAGES.get(raw)
            if not raw and kind=="Proposed Residential":
                stage = "Proposed"
            statuses.add(stage or "Status unknown")
            units = a.get("Units")
            count = f" ({units} units)" if units and "Residential" in kind else ""
            phases.append(f"{kind}{count} — {raw or stage or 'status unknown'}")
        group = "other" if len(uses)>1 else ("homes" if "Residential" in kind else "business")
        if name in {"City of Mebane Water Tower","WRRF Expansion","The Summit Church","Grace Outreach Ministry"}:
            group = "other"
        row = dict(key="mebane:"+ids[0], name=name, number=case, source_id=",".join(ids),
                   group=group, type="Mixed use" if len(uses)>1 else kind,
                   kind="Mixed use" if len(uses)>1 else kind,
                   status=next(iter(statuses)) if len(statuses)==1 else "Multiple stages",
                   description=". ".join(phases)+(". Case "+case if case else "")+". City map status only.",
                   link=LAYER+"/query?where=OBJECTID%20IN%20("+",".join(ids)+")&outFields="+FIELDS+"&returnGeometry=false&f=html",
                   link_label="City GIS checked "+today.isoformat(), source_checked=today.isoformat(),
                   source_adapter="mebane_api",dates=dict.fromkeys(("proposed","approved","construction_start","completed")))
        center = parts[0].get("centroid") or {}
        lat,lon = center.get("y"),center.get("x")
        if lat and lon and 35.9<lat<36.3 and -79.5<lon<-79.0:
            row.update(lat=lat,lon=lon)
        result.append(row)
    return result


def agendas(fetch, known):
    markup = fetch(COUNCIL).decode("utf8","replace")
    matches = re.findall(r'<a href="(https://cityofmebanenc.gov/meetings/[a-z0-9-]+/)" rel="bookmark">([^<]+)</a>',markup,re.I)
    from pdflist import name_date
    rows = []
    for url, title in matches[:15]:
        day = name_date(title)
        if not day:
            continue
        key = "meb-"+url.split("/")[-2]
        if key in known:
            rows.append(known[key])
            continue
        detail = fetch(url).decode("utf8","replace")
        link = re.search(r'href="(https://storage\.googleapis\.com/proudcity/mebanenc/[\w/.-]*agenda[\w.-]*\.pdf)"',detail,re.I)
        if link:
            rows.append(dict(id=key,board="City Council",meeting_date=day,title=title,url=url,file_url=link[1]))
    return rows
