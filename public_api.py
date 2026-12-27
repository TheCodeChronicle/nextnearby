"""Read-only public development API adapter. No applicant or owner fields."""
import re
from urllib.parse import urlencode
from devmap import fetch_json, merge, key_of

MORRISVILLE = "https://services.arcgis.com/ud8kSLNkfBb9WX8U/ArcGIS/rest/services/Development_Projects/FeatureServer/0"
FIELDS = "OBJECTID,PROJ_NAME,PROJ_DES,STATUS,PROJ_NUM"
COMMERCIAL = re.compile(r"\b(?:commercial|retail|restaurant|office|warehouse|industrial|hotel|grocery|medical|dental|shopping center|mixed.use|daycare|child care|self.storage|tenant upfit|business park)\b", re.I)
EXCLUDED = re.compile(r"\b(?:gun shop|firearms|liquor store|vape shop|dispensary|casino|sports betting|tobacco shop)\b", re.I)
STATUS = {"approved":"approved", "in review":"proposed", "vetting accepted for review":"proposed", "under construction":"under construction", "recently completed":"completed"}

HOUSING = re.compile(r"\b(?:apartments?|multi[- ]?family|single[- ]?family|townhomes?|townhouses?|residential (?:major )?subdivision|duplexes|dwelling units?|condominiums?)\b", re.I)
BUSINESS_USE = re.compile(r"\b(?:dance studio|hotel|fitness center|coffee|credit union|event center|hospital|manufacturing|automotive repair|concrete plant)\b",re.I)


def map_location(feature):
    """Use only returned WGS84 points and service-calculated polygon centroids."""
    for field in ("centroid", "geometry"):
        point = feature.get(field)
        if not isinstance(point, dict):
            continue
        x, y = point.get("x"), point.get("y")
        if not all(type(v) in (int,float) for v in (x,y)):
            continue
        if -80 < x < -77 and 35 < y < 37:
            return {"lat":y,"lon":x,"coordinate_source":"ArcGIS "+("centroid" if field=="centroid" else "point")}
    return {}


def use_group(name, desc, typ=""):
    label = name+" "+desc+" "+typ
    if typ.lower()=="rezoning" or "rezoning" in name.lower():
        return "other"
    if HOUSING.search(label) and not re.search(r"\bmixed[ -]use\b",label,re.I):
        return "homes"
    if COMMERCIAL.search(label) or BUSINESS_USE.search(label):
        return "business"
    return "other"


def fetch_projects(fetch_fn=fetch_json, *, checked=None):
    meta = fetch_fn(MORRISVILLE + "?f=json")
    available = {f["name"] for f in meta.get("fields", [])}
    if not set(FIELDS.split(",")).issubset(available):
        raise RuntimeError("Morrisville API schema unavailable or changed")
    rows, seen = [], set()
    for offset in range(0, 20000, 500):
        params = {"where":"1=1", "outFields":FIELDS, "returnGeometry":"false","returnCentroid":"true","outSR":4326,
                  "orderByFields":"OBJECTID ASC", "resultOffset":offset,
                  "resultRecordCount":500, "f":"json"}
        data = fetch_fn(MORRISVILLE + "/query?" + urlencode(params))
        if "error" in data or not isinstance(data.get("features"), list):
            raise RuntimeError("Morrisville API query failed")
        features = data["features"]
        for feature in features:
            a = feature.get("attributes") or {}
            oid = a.get("OBJECTID")
            if oid is None or oid in seen:
                raise RuntimeError("Invalid or repeated API record")
            seen.add(oid)
            name = str(a.get("PROJ_NAME") or "").strip()
            desc = str(a.get("PROJ_DES") or "").strip()
            status = STATUS.get(str(a.get("STATUS") or "").strip().lower())
            expanded = bool(checked and str(a.get("PROJ_NUM") or "").strip())
            if not name or not status or not (expanded or COMMERCIAL.search(name+" "+desc)) or EXCLUDED.search(name+" "+desc):
                continue
            if expanded and "review" in str(a["STATUS"]).lower():
                status = "under review"
            group = use_group(name,desc) if expanded else "business"
            rows.append({"name":name, "status":status, "description":desc,
                         **map_location(feature), **({"source_checked":checked.isoformat()} if checked else {}),
                         "group":group, "type":{"business":"Non-Residential","homes":"Residential","other":"Development"}[group],
                         "kind":{"business":"Commercial development","homes":"Housing","other":"Municipal project"}[group], "source_adapter":"morrisville_api",
                         "source_id":str(a.get("PROJ_NUM") or oid),
                         "link":MORRISVILLE, "link_label":"Official development map",
                         "dates":dict.fromkeys(("proposed","approved","construction_start","completed"))})
        if not data.get("exceededTransferLimit") and len(features)<500:
            return rows
        if not features:
            raise RuntimeError("Incomplete API pagination")
    raise RuntimeError("API pagination safety limit")

def review_morrisville(records):
    """Withhold all versions of a disputed identity from the update batch."""
    accepted, disputed = {}, set()
    ignore = {"lat", "lon", "coordinate_source", "coordinate_conflict"}
    for row in records:
        number = str(row["source_id"]).strip()
        item = dict(row, source_id=number)
        identity = (key_of(item), number.casefold())
        if identity in disputed:
            continue
        old = accepted.get(identity)
        if old and old != item:
            before = {k:v for k,v in old.items() if k not in ignore}
            after = {k:v for k,v in item.items() if k not in ignore}
            if before != after:
                disputed.add(identity)
                del accepted[identity]
                continue
            item = dict(after, coordinate_conflict=True)
        accepted[identity] = item
    return list(accepted.values()), sorted({name for name, _ in disputed})


def merge_preserving(prev, current, today):
    # Preserve curated evidence and old records when a feed omits them.
    eligible = [p for p in current if not (key_of(p) in prev and
                prev[key_of(p)].get("source_adapter") != p.get("source_adapter", "morrisville_api"))]
    distinct = {}
    def identity(row):
        return row.get("source_adapter"), str(row.get("source_id") or "").strip().casefold()
    def permit_identity(row):
        adapter, number = identity(row)
        # One municipal permit can cover multiple named sites (e.g. bus stops).
        return (adapter,number," ".join(row["name"].lower().split())) if adapter=="morrisville_api" else (adapter,number)
    prior = {permit_identity(p):k for k,p in prev.items() if p.get("source_id")}
    for record in eligible:
        key = key_of(record)
        adapter, number = identity(record)
        # Same-name permits must keep separate histories. Reuse the original
        # published key even if the service returns the records in reverse order.
        if adapter in ("lee_api", "morrisville_api") and number:
            key = prior.get(permit_identity(record), key)
            existing = distinct.get(key) or prev.get(key)
            if existing and identity(existing) != (adapter,number):
                key = f"{adapter}:{number}" if adapter=="lee_api" else f"{adapter}:{number}:{key}"
            if key != key_of(record):
                record = dict(record, key=key)
            prior[permit_identity(record)] = key
        if key in distinct and distinct[key] != record:
            ignore = {"lat", "lon", "coordinate_source", "coordinate_conflict"}
            before = {k:v for k,v in distinct[key].items() if k not in ignore}
            after = {k:v for k,v in record.items() if k not in ignore}
            if before != after:
                raise ValueError("Conflicting source records for " + key)
            record = dict(after, coordinate_conflict=True)
        distinct[key] = record
    updated, events = merge(prev, list(distinct.values()), today)
    return {**prev, **updated}, events


LEE = "https://services1.arcgis.com/XuFUQlKbcaxhKrdd/ArcGIS/rest/services/Development/FeatureServer/1"
LEE_FIELDS = "OBJECTID,Project_Nu,Name,Descriptio,Status,Type,Jurisdicti"
LEE_JURISDICTIONS = {
    "sanford": {"sanford", "city of sanford"},
    "broadway": {"broadway", "town of broadway"},
    "lee-county": {"lee county", "unincorporated lee county", "county of lee", "county"},
}
LEE_STATUS = {
    **STATUS, "proposed":"proposed", "pending":"proposed",
    "under review":"proposed", "in progress":"under construction",
    "completed":"completed", "complete":"completed", "construction":"under construction",
}

def _diagnostic_count(diagnostics, reason):
    if diagnostics is not None:
        diagnostics[reason] = diagnostics.get(reason, 0) + 1


def fetch_lee(slug, fetch_fn=fetch_json, *, checked=None, diagnostics=None):
    meta = fetch_fn(LEE + "?f=json")
    if not set(LEE_FIELDS.split(",")).issubset({f["name"] for f in meta.get("fields", [])}):
        raise RuntimeError("Lee development schema unavailable")
    rows, seen = [], set()
    for offset in range(0, 20000, 250):
        params = {"where":"1=1", "outFields":LEE_FIELDS, "returnGeometry":"false","returnCentroid":"true","outSR":4326,
                  "orderByFields":"OBJECTID ASC", "resultOffset":offset,
                  "resultRecordCount":250, "f":"json"}
        data = fetch_fn(LEE + "/query?" + urlencode(params))
        if "error" in data or not isinstance(data.get("features"), list):
            raise RuntimeError("Lee development query failed")
        features = data["features"]
        for feature in features:
            a = feature.get("attributes") or {}
            oid = a.get("OBJECTID")
            if oid is None or oid in seen:
                raise RuntimeError("Invalid or repeated Lee record")
            seen.add(oid)
            _diagnostic_count(diagnostics, "rows_received")
            jurisdiction = str(a.get("Jurisdicti") or "").strip().lower()
            if jurisdiction not in LEE_JURISDICTIONS[slug]:
                _diagnostic_count(diagnostics, "other_jurisdiction")
                continue
            name = str(a.get("Name") or "").strip()
            desc = str(a.get("Descriptio") or "").strip()
            typ = str(a.get("Type") or "").strip()
            status = LEE_STATUS.get(str(a.get("Status") or "").strip().lower(), "Status unknown")
            expanded = bool(checked and str(a.get("Project_Nu") or "").strip() and typ.lower() in
                            {"major subdivision","multi-family development","rezoning","mixed use"})
            if not name:
                _diagnostic_count(diagnostics, "missing_name")
                continue
            if not (expanded or COMMERCIAL.search(name+" "+desc+" "+typ)):
                _diagnostic_count(diagnostics, "nonqualifying_use")
                continue
            if EXCLUDED.search(name+" "+desc+" "+typ):
                _diagnostic_count(diagnostics, "excluded_use")
                continue
            _diagnostic_count(diagnostics, "accepted")
            group = use_group(name,desc,typ) if expanded else "business"
            if expanded and str(a.get("Status") or "").strip().lower() in {"under review","in review"}:
                status = "under review"
            rows.append({"name":name,"status":status,"description":desc,
                         **map_location(feature), **({"source_checked":checked.isoformat()} if checked else {}),
                         "group":group,"type":typ if expanded else "Non-Residential",
                         "kind":typ if expanded else "Commercial development","source_adapter":"lee_api",
                         "source_id":str(a.get("Project_Nu") or oid),
                         "link":LEE,"link_label":"Official development map",
                         "dates":dict.fromkeys(("proposed","approved","construction_start","completed"))})
        if not data.get("exceededTransferLimit") and len(features)<250:
            return rows
        if not features:
            raise RuntimeError("Incomplete Lee pagination")
    raise RuntimeError("Lee pagination safety limit")


RALEIGH_BASE = "https://services.arcgis.com/v400IkDOw1ad7Yad/ArcGIS/rest/services/"
RALEIGH_SERVICES = {"pending":"Building_Permits_Pending", "issued":"Building_Permits_Issued_Past_180_Days"}
RALEIGH_FIELDS = "OBJECTID,permitnum,projectname,grouptenantname,permitclassmapped,workclassmapped,workclass,proposeduse,applieddate,issueddate,coissueddate,statuscurrentmapped"

def fetch_raleigh_permits(today, fetch_fn=fetch_json):
    from datetime import timedelta
    from devmap import _day
    records = {}
    for mode, service in RALEIGH_SERVICES.items():
        layer = RALEIGH_BASE + service + "/FeatureServer/0"
        meta = fetch_fn(layer + "?f=json")
        if not set(RALEIGH_FIELDS.split(",")).issubset({f["name"] for f in meta.get("fields", [])}):
            raise RuntimeError("Raleigh permit schema changed")
        seen = set()
        since = (today - timedelta(days=180)).isoformat()
        where = "UPPER(permitclassmapped) IN ('NON-RESIDENTIAL','COMMERCIAL') AND applieddate >= TIMESTAMP '" + since + " 00:00:00'"
        for offset in range(0, 20000, 500):
            q = urlencode({"where":where,"outFields":RALEIGH_FIELDS,"returnGeometry":"true","outSR":4326,
                           "orderByFields":"OBJECTID ASC","resultOffset":offset,"resultRecordCount":500,"f":"json"})
            data = fetch_fn(layer + "/query?" + q)
            if "error" in data or not isinstance(data.get("features"),list):
                raise RuntimeError("Raleigh permit query failed")
            features = data["features"]
            for f in features:
                a = f.get("attributes") or {}
                oid = a.get("OBJECTID")
                if oid is None or oid in seen:
                    raise RuntimeError("Raleigh permit pagination repeated")
                seen.add(oid)
                num = str(a.get("permitnum") or "").strip()
                name = str(a.get("grouptenantname") or a.get("projectname") or "").strip()
                use = str(a.get("proposeduse") or "")
                work = str(a.get("workclassmapped") or "") + " " + str(a.get("workclass") or "")
                raw = str(a.get("statuscurrentmapped") or "").lower()
                if not num or not name or str(a.get("permitclassmapped") or "").strip().lower() not in {"commercial","non-residential"}:
                    continue
                if not COMMERCIAL.search(name+" "+use) or EXCLUDED.search(name+" "+use):
                    continue
                if not re.search(r"new|addition|alteration|upfit|tenant|change of use", work, re.I):
                    continue
                if re.search(r"void|cancel|withdraw|denied|expired",raw):
                    continue
                co = _day(a.get("coissueddate"))
                issued = _day(a.get("issueddate"))
                status = "completed" if co else ("approved" if issued else "proposed")
                desc = "Commercial building permit "+num+". "+("Occupancy certificate issued; business opening not verified." if co else "Permit issued; construction and opening not verified." if issued else "Permit application; approval and opening not verified.")
                key = "permit:raleigh:"+num.lower()
                records[key] = {"key":key,"name":name,"status":status,"description":desc,
                    "number":num,"group":"business","type":"Non-Residential","kind":"Commercial permit",
                    **map_location(f),"source_adapter":"raleigh_permits","source_id":num,"link":layer,
                    "link_label":"Official permit data","dates":{"proposed":_day(a.get("applieddate")),
                    "approved":issued,"construction_start":None,"completed":co}}
            if not data.get("exceededTransferLimit") and len(features)<500:
                break
            if not features:
                raise RuntimeError("Incomplete Raleigh pagination")
        else:
            raise RuntimeError("Raleigh pagination safety limit")
    return list(records.values())


WAKE = "https://services1.arcgis.com/a7CWfuGP5ZnLYE7I/arcgis/rest/services/BuildingPermits/FeatureServer/0"
WAKE_FIELDS = "OBJECTID,PERMIT_NUMBER,APPLICATION_DATE,ISSUE_DATE,FINALED_DATE,PERMIT_STATUS,DISTRICT,PERMIT_TYPE,WORK_CLASS,PROPOSED_USE"
WAKE_DISTRICTS = {"fuquay-varina":"Fuquay Varina","knightdale":"Knightdale","wendell":"Wendell","rolesville":"Rolesville","zebulon":"Zebulon"}

def fetch_wake_county(today, fetch_fn=fetch_json):
    """Use explicit county districts only. Never infer a district from a postal city."""
    q = urlencode({"where":"DISTRICT IS NOT NULL", "outFields":"DISTRICT",
                   "returnDistinctValues":"true", "returnGeometry":"false", "f":"json"})
    data = fetch_fn(WAKE+"/query?"+q)
    if "error" in data or data.get("exceededTransferLimit") or not isinstance(data.get("features"),list):
        raise RuntimeError("Could not verify Wake permit districts")
    allowed = {"wake county", "unincorporated wake county", "wake county unincorporated",
               "wake county (unincorporated)", "unincorporated"}
    districts = {f["attributes"]["DISTRICT"] for f in data["features"]}
    matches = sorted(d for d in districts if isinstance(d,str) and d.casefold() in allowed)
    if not matches:
        raise RuntimeError("No recognized Wake County permit district")
    return [row for district in matches for row in _wake_district(district,today,fetch_fn)]


def fetch_wake_permits(slug, today, fetch_fn=fetch_json, *, diagnostics=None):
    # Resolve only exact normalized official district labels, never postal cities.
    expected = WAKE_DISTRICTS[slug]
    norm = lambda value: re.sub(r"[^a-z0-9]", "", value.casefold())
    q = urlencode({"where":"DISTRICT IS NOT NULL","outFields":"DISTRICT",
                   "returnDistinctValues":"true","returnGeometry":"false","f":"json"})
    data = fetch_fn(WAKE+"/query?"+q)
    if "error" in data or data.get("exceededTransferLimit") or not isinstance(data.get("features"),list):
        raise RuntimeError("Could not verify municipal permit district")
    matches = sorted({d for f in data["features"] if isinstance(d := f.get("attributes",{}).get("DISTRICT"),str)
                      and norm(d)==norm(expected)})
    if not matches:
        raise RuntimeError("Configured municipal permit district not present in county inventory")
    rows = {}
    for district in matches:
        for row in _wake_district(district,today,fetch_fn, diagnostics=diagnostics):
            rows[row["key"]] = row
    return list(rows.values())


def _wake_district(district, today, fetch_fn, *, diagnostics=None):
    from datetime import timedelta
    from devmap import _day
    meta = fetch_fn(WAKE + "?f=json")
    if not set(WAKE_FIELDS.split(",")).issubset({f["name"] for f in meta.get("fields", [])}):
        raise RuntimeError("Wake permit schema changed")
    since = (today - timedelta(days=365)).isoformat()
    district_sql = district.replace("'", "''")
    where = f"DISTRICT = '{district_sql}' AND PERMIT_TYPE = 'Commercial Building' AND APPLICATION_DATE >= TIMESTAMP '{since} 00:00:00'"
    rows, seen = {}, set()
    for offset in range(0,20000,250):
        q = urlencode({"where":where,"outFields":WAKE_FIELDS,"returnGeometry":"true","outSR":4326,"orderByFields":"OBJECTID ASC","resultOffset":offset,"resultRecordCount":250,"f":"json"})
        data = fetch_fn(WAKE+"/query?"+q)
        if "error" in data or not isinstance(data.get("features"),list):
            raise RuntimeError("Wake permit query failed")
        features = data["features"]
        for f in features:
            a = f.get("attributes") or {}
            oid = a.get("OBJECTID")
            if oid is None or oid in seen:
                raise RuntimeError("Wake permit pagination repeated")
            seen.add(oid)
            _diagnostic_count(diagnostics, "rows_received")
            if a.get("DISTRICT") != district or a.get("PERMIT_TYPE") != "Commercial Building":
                _diagnostic_count(diagnostics, "district_or_permit_type_mismatch")
                continue
            num = str(a.get("PERMIT_NUMBER") or "").strip()
            use = str(a.get("PROPOSED_USE") or "").strip()
            work = str(a.get("WORK_CLASS") or "")
            raw = str(a.get("PERMIT_STATUS") or "").lower()
            for excluded, reason in ((not num, "missing_permit_number"),
                                     (not COMMERCIAL.search(use), "nonqualifying_use"),
                                     (bool(EXCLUDED.search(use)), "excluded_use"),
                                     (not re.search(r"new|addition|alteration|renovation",work,re.I), "nonqualifying_work"),
                                     (bool(re.search(r"void|cancel|withdraw|denied|expired",raw)), "inactive_permit")):
                if excluded:
                    _diagnostic_count(diagnostics, reason)
                    break
            else:
                reason = None
            if reason is not None:
                continue
            _diagnostic_count(diagnostics, "accepted")
            issued, final = _day(a.get("ISSUE_DATE")), _day(a.get("FINALED_DATE"))
            status = "completed" if final else "approved" if issued else "proposed"
            key = "permit:wake:"+num.lower()
            rows[key] = {"key":key,"name":"Commercial permit "+num,"number":num,"status":status,
                "description":"County permit district: "+district+". Commercial construction permit; business identity and opening not verified.",
                "group":"other","type":"Commercial permit","kind":"Commercial permit",**map_location(f),"source_adapter":"wake_permits",
                "source_id":num,"link":WAKE,"link_label":"Official county permit data",
                "dates":{"proposed":_day(a.get("APPLICATION_DATE")),"approved":issued,"construction_start":None,"completed":final}}
        if not data.get("exceededTransferLimit") and len(features)<250:
            return list(rows.values())
        if not features:
            raise RuntimeError("Incomplete Wake pagination")
    raise RuntimeError("Wake pagination safety limit")


CARY_PLAN = "https://maps-apis.carync.gov/server/rest/services/Development/DevelopmentApplications/FeatureServer/4"
CARY_FIELDS = "OBJECTID,ApplicationName,ApplicationNumber,ApplicationDate,ActionDate,Status,UseGroup,CommercialSqFt,OfficeSqFt,IndustrialSqFt,HotelRooms,ProjectCompletionDate"

def fetch_cary_plans(today, fetch_fn=fetch_json):
    from datetime import timedelta
    from devmap import _day
    meta = fetch_fn(CARY_PLAN+"?f=json")
    if not set(CARY_FIELDS.split(",")).issubset({f["name"] for f in meta.get("fields",[])}):
        raise RuntimeError("Cary plan schema changed")
    since = (today-timedelta(days=730)).isoformat()
    where = f"ApplicationDate >= TIMESTAMP '{since} 00:00:00'"
    rows, seen = {}, set()
    for offset in range(0,20000,250):
        q = urlencode({"where":where,"outFields":CARY_FIELDS,"returnGeometry":"false","returnCentroid":"true","outSR":4326,"orderByFields":"OBJECTID ASC","resultOffset":offset,"resultRecordCount":250,"f":"json"})
        data = fetch_fn(CARY_PLAN+"/query?"+q)
        if "error" in data or not isinstance(data.get("features"),list):
            raise RuntimeError("Cary plan query failed")
        features = data["features"]
        for f in features:
            a = f.get("attributes") or {}
            oid = a.get("OBJECTID")
            if oid is None or oid in seen:
                raise RuntimeError("Cary plan pagination repeated")
            seen.add(oid)
            name = str(a.get("ApplicationName") or "").strip()
            num = str(a.get("ApplicationNumber") or "").strip()
            group = str(a.get("UseGroup") or "").lower().strip()
            status = {"in review":"proposed","approved":"approved","active":"under construction","complete":"completed","completed":"completed"}.get(str(a.get("Status") or "").lower().strip())
            sqft = sum(a.get(k) or 0 for k in ("CommercialSqFt","OfficeSqFt","IndustrialSqFt"))
            if not name or not re.fullmatch(r"\d{2}-DP-\d+",num,re.I) or not status or EXCLUDED.search(name):
                continue
            if not (sqft>0 or (a.get("HotelRooms") or 0)>0 or group in {"commercial","industrial","mixed - commercial/residential"}):
                continue
            key = "an:"+num.lower()
            rows[key] = {"key":key,"name":name,"number":num,"status":status,"group":"business","type":"Non-Residential","kind":"Commercial development",**map_location(f),"source_adapter":"cary_plan_api","source_id":num,"link":CARY_PLAN,"link_label":"Official development plan data","description":"Municipal development application; business opening not verified.","non_res_sq_ft":sqft or None,"dates":{"proposed":_day(a.get("ApplicationDate")),"approved":_day(a.get("ActionDate")) if status!="proposed" else None,"construction_start":None,"completed":_day(a.get("ProjectCompletionDate")) if status=="completed" else None}}
        if not data.get("exceededTransferLimit") and len(features)<250:
            return list(rows.values())
        if not features:
            raise RuntimeError("Incomplete Cary pagination")
    raise RuntimeError("Cary pagination safety limit")


HARNETT = "https://gis.harnett.org/arcgis/rest/services/Planning/Permits/MapServer/0"
HARNETT_FIELDS = "OBJECTID,PERMIT_NO,Applied_Date,Issued_Date,Finaled_Date,PermitType,PermitSubType,STATUS,City"
HARNETT_SUBTYPES = {"MERCANTILE OR RETAIL SALES", "BUSINESS", "OFFICE", "FACTORY INDUSTRIAL", "STORAGE", "COMMERCIAL MODULAR"}

def fetch_harnett_permits(today, fetch_fn=fetch_json):
    """County-issued commercial leads; postal city is not municipal jurisdiction."""
    from datetime import timedelta
    from devmap import _day
    meta = fetch_fn(HARNETT+"?f=json")
    if not set(HARNETT_FIELDS.split(",")).issubset({f["name"] for f in meta.get("fields",[])}):
        raise RuntimeError("Harnett permit schema changed")
    since = (today-timedelta(days=180)).isoformat()
    where = f"PermitType = 'BUILDING COMMERCIAL' AND Applied_Date >= TIMESTAMP '{since} 00:00:00'"
    ids = fetch_fn(HARNETT+"/query?"+urlencode({"where":where,"returnIdsOnly":"true","f":"json"}))
    if "error" in ids or not isinstance(ids.get("objectIds"),list):
        raise RuntimeError("Harnett ID query failed")
    object_ids = sorted(set(ids["objectIds"]))
    if len(object_ids)>10000:
        raise RuntimeError("Harnett record safety limit")
    rows = {}
    for start in range(0,len(object_ids),100):
        batch = object_ids[start:start+100]
        data = fetch_fn(HARNETT+"/query?"+urlencode({"objectIds":",".join(map(str,batch)),"outFields":HARNETT_FIELDS,"returnGeometry":"false","f":"json"}))
        if "error" in data or not isinstance(data.get("features"),list):
            raise RuntimeError("Harnett record query failed")
        returned = {f.get("attributes",{}).get("OBJECTID") for f in data["features"]}
        if returned != set(batch):
            raise RuntimeError("Incomplete Harnett response")
        for f in data["features"]:
            a = f.get("attributes") or {}
            num = str(a.get("PERMIT_NO") or "").strip()
            sub = str(a.get("PermitSubType") or "").strip().upper()
            raw = str(a.get("STATUS") or "").lower()
            if not num or a.get("PermitType") != "BUILDING COMMERCIAL" or sub not in HARNETT_SUBTYPES or re.search(r"void|cancel|withdraw|denied|expired",raw):
                continue
            issued, final = _day(a.get("Issued_Date")), _day(a.get("Finaled_Date"))
            key = "permit:harnett:"+num.lower()
            rows[key] = {"key":key,"name":"Commercial permit "+num,"number":num,"status":"completed" if final else "approved" if issued else "proposed","group":"other","type":"Commercial permit","kind":"Commercial permit","source_adapter":"harnett_permits","source_id":num,"link":HARNETT,"link_label":"Official county permit data","description":"County-issued commercial permit. Municipal jurisdiction and business opening not verified.","dates":{"proposed":_day(a.get("Applied_Date")),"approved":issued,"construction_start":None,"completed":final}}
    return list(rows.values())


PITTSBORO = "https://services8.arcgis.com/fzka8tufKVJXJQwA/arcgis/rest/services/Rezoning_8282026/FeatureServer/0"
ORANGE = "https://services5.arcgis.com/VIBXA0MYUeufZ3XC/arcgis/rest/services/Current_Projects/FeatureServer/0"
PITTSBORO_FIELDS = "OBJECTID,Project_Name,Project_Number,Project_Description,Status,Commercial,Date"
ORANGE_FIELDS = "OBJECTID,Name,CaseNumber,Project_Type,Request,Status,Project_Status,Project_Added"

def read_public_layer(layer, fields, fetch_fn=fetch_json):
    meta = fetch_fn(layer+"?f=json")
    if not set(fields.split(",")).issubset({f["name"] for f in meta.get("fields",[])}):
        raise RuntimeError("Development layer schema changed")
    rows, seen = [], set()
    for offset in range(0,10000,250):
        q = urlencode({"where":"1=1","outFields":fields,"returnGeometry":"false",**({"returnCentroid":"true","outSR":4326} if layer==PITTSBORO else {}),"orderByFields":"OBJECTID ASC","resultOffset":offset,"resultRecordCount":250,"f":"json"})
        data = fetch_fn(layer+"/query?"+q)
        if "error" in data or not isinstance(data.get("features"),list):
            raise RuntimeError("Development layer query failed")
        features = data["features"]
        for f in features:
            a = f.get("attributes") or {}
            oid = a.get("OBJECTID")
            if oid is None or oid in seen:
                raise RuntimeError("Development layer pagination repeated")
            seen.add(oid)
            rows.append(dict(a,_pin=map_location(f)) if layer==PITTSBORO else a)
        if not data.get("exceededTransferLimit") and len(features)<250:
            return rows
        if not features:
            raise RuntimeError("Incomplete development layer pagination")
    raise RuntimeError("Development layer safety limit")

def fetch_pittsboro(today, fetch_fn=fetch_json, *, all_cases=False):
    from datetime import timedelta
    from devmap import _day
    rows = {}
    for a in read_public_layer(PITTSBORO,PITTSBORO_FIELDS,fetch_fn):
        name = str(a.get("Project_Name") or "").strip()
        num = str(a.get("Project_Number") or "").strip()
        desc = str(a.get("Project_Description") or "")
        raw = str(a.get("Status") or "").strip().lower()
        when = _day(a.get("Date"))
        status = {"approved":"approved","proposed":"proposed","pending":"proposed","under review":"proposed","in review":"proposed"}.get(raw)
        commercial = str(a.get("Commercial") or "").strip().lower()
        if not name or not num or not status or not (all_cases or commercial in {"yes","true","1"} or COMMERCIAL.search(name+" "+desc)) or EXCLUDED.search(name+" "+desc):
            continue
        if not when or when < (today-timedelta(days=730)).isoformat():
            continue
        if raw in ("under review","in review"):
            status = "under review"
        key = "rezoning:pittsboro:"+num.lower()
        rows[key] = {"key":key,"name":name,"number":num,"status":status,"group":"other","type":"Rezoning","kind":"Rezoning","source_checked":today.isoformat(),**a.get("_pin",{}),"source_adapter":"pittsboro_api","source_id":num,"description":"Rezoning in Pittsboro planning jurisdiction; construction and opening not verified.","link":PITTSBORO,"link_label":"Official rezoning map","dates":dict.fromkeys(("proposed","approved","construction_start","completed"))}
    return list(rows.values())

def fetch_orange_projects(fetch_fn=fetch_json):
    rows = {}
    for a in read_public_layer(ORANGE,ORANGE_FIELDS,fetch_fn):
        name = str(a.get("Name") or "").strip()
        num = str(a.get("CaseNumber") or "").strip()
        desc = str(a.get("Request") or "")+" "+str(a.get("Project_Type") or "")
        raw = str(a.get("Project_Status") or a.get("Status") or "").strip().lower()
        status = {"approved":"approved","proposed":"proposed","pending":"proposed","under review":"proposed","in review":"proposed","under construction":"under construction"}.get(raw,"Status unknown")
        if not name or not num or not COMMERCIAL.search(name+" "+desc) or EXCLUDED.search(name+" "+desc) or re.search(r"denied|withdraw|cancel|complete|expired",raw):
            continue
        key = "orange:"+num.lower()
        rows[key] = {"key":key,"name":name,"number":num,"status":status,"group":"other","type":"Commercial development","kind":"County planning lead","source_adapter":"orange_api","source_id":num,"description":"Orange County planning record; municipal jurisdiction and business opening not verified.","link":ORANGE,"link_label":"Official county project map","dates":dict.fromkeys(("proposed","approved","construction_start","completed"))}
    return list(rows.values())

DURHAM_CASES = "https://webgis2.durhamnc.gov/server/rest/services/PublicServices/Planning/MapServer/17"
DURHAM_FIELDS = "OBJECTID,A_NUMBER,A_DATE,A_PROJECT_NAME,AppStatus,AppType"

def fetch_durham_region(today, fetch_fn=fetch_json):
    """Combined city/county planning cases; never infer municipal boundaries."""
    from datetime import timedelta
    meta = fetch_fn(DURHAM_CASES+"?f=json")
    if not set(DURHAM_FIELDS.split(",")).issubset({f["name"] for f in meta.get("fields",[])}):
        raise RuntimeError("Durham planning schema unavailable")
    cutoff = (today-timedelta(days=365)).isoformat()
    rows, seen = [], set()
    for offset in range(0,20000,500):
        params={"where":f"A_DATE >= DATE '{cutoff}'","outFields":DURHAM_FIELDS,
                "returnGeometry":"false","orderByFields":"OBJECTID ASC",
                "resultOffset":offset,"resultRecordCount":500,"f":"json"}
        data=fetch_fn(DURHAM_CASES+"/query?"+urlencode(params))
        if "error" in data or not isinstance(data.get("features"),list):
            raise RuntimeError("Durham case query failed")
        features=data["features"]
        for feature in features:
            a=feature.get("attributes") or {}
            oid=a.get("OBJECTID")
            if oid is None or oid in seen: raise RuntimeError("Invalid Durham pagination")
            seen.add(oid)
            name=str(a.get("A_PROJECT_NAME") or "").strip()
            typ=str(a.get("AppType") or "").strip()
            if not name or not COMMERCIAL.search(name) or EXCLUDED.search(name+" "+typ):
                continue
            source_status=str(a.get("AppStatus") or "").strip()
            status={"approved":"approved","pending":"proposed","in review":"proposed","under review":"proposed"}.get(source_status.lower(),"Status unknown")
            ref=str(a.get("A_NUMBER") or oid)
            rows.append({"key":"durham-region:"+ref.lower(),"name":name,"number":ref,
                         "source_id":ref,"source_adapter":"durham_region","status":status,
                         "group":"other","type":"Commercial planning","kind":"Planning case",
                         "description":"Combined Durham city/county planning case. Recorded status: "+source_status+". Municipal jurisdiction and business opening not verified.",
                         "link":DURHAM_CASES,"link_label":"Official planning layer",
                         "dates":dict.fromkeys(("proposed","approved","construction_start","completed"))})
        if len(features)<500 and not data.get("exceededTransferLimit"): return rows
        if not features: raise RuntimeError("Incomplete Durham pagination")
    raise RuntimeError("Durham pagination safety limit")


HARNETT_PROJECTS = "https://gis.harnett.org/arcgis/rest/services/Planning/Projects/MapServer/0"
HARNETT_PROJECT_FIELDS = "OBJECTID,PROJECT_NO,PROJECTTYPE,PROJECTSUBTYPE,LAND_USE,APPLIED,APPROVED,CLOSED,STATUS"

def fetch_harnett_projects(today, fetch_fn=fetch_json):
    """Recent commercial planning leads; only structured, non-personal fields."""
    from datetime import timedelta
    from devmap import _day
    meta=fetch_fn(HARNETT_PROJECTS+"?f=json")
    if not set(HARNETT_PROJECT_FIELDS.split(",")).issubset({f["name"] for f in meta.get("fields",[])}):
        raise RuntimeError("Harnett project schema changed")
    since=(today-timedelta(days=365)).isoformat()
    ids=fetch_fn(HARNETT_PROJECTS+"/query?"+urlencode({"where":f"APPLIED >= TIMESTAMP '{since} 00:00:00'","returnIdsOnly":"true","f":"json"}))
    if "error" in ids or not isinstance(ids.get("objectIds"),list):
        raise RuntimeError("Harnett project ID query failed")
    object_ids=sorted(set(ids["objectIds"]))
    if len(object_ids)>10000: raise RuntimeError("Harnett project safety limit")
    rows={}
    for start in range(0,len(object_ids),100):
        batch=object_ids[start:start+100]
        data=fetch_fn(HARNETT_PROJECTS+"/query?"+urlencode({"objectIds":",".join(map(str,batch)),"outFields":HARNETT_PROJECT_FIELDS,"returnGeometry":"false","f":"json"}))
        if "error" in data or not isinstance(data.get("features"),list): raise RuntimeError("Harnett project query failed")
        if {f.get("attributes",{}).get("OBJECTID") for f in data["features"]}!=set(batch): raise RuntimeError("Incomplete Harnett project response")
        for feature in data["features"]:
            a=feature.get("attributes") or {}
            ref=str(a.get("PROJECT_NO") or "").strip()
            category=" ".join(str(a.get(k) or "") for k in ("PROJECTTYPE","PROJECTSUBTYPE","LAND_USE"))
            raw=str(a.get("STATUS") or "").strip().lower()
            if not re.fullmatch(r"[A-Za-z0-9-]{3,40}",ref) or not any(c.isdigit() for c in ref): continue
            if not COMMERCIAL.search(category) or EXCLUDED.search(category) or re.search(r"void|cancel|withdraw|denied|expired",raw): continue
            applied=_day(a.get("APPLIED"))
            if not applied or not since<=applied<=today.isoformat(): continue
            approved=_day(a.get("APPROVED"))
            status="approved" if raw=="approved" else "proposed" if raw in ("pending","in review","under review","submitted","applied") else "Status unknown"
            key="harnett-project:"+ref.lower()
            rows[key]={"key":key,"name":"Commercial planning project "+ref,"number":ref,"source_id":ref,"source_adapter":"harnett_projects","status":status,"group":"other","type":"Commercial planning","kind":"Planning project lead","description":"County commercial planning record. Municipal jurisdiction, tenant and opening not verified.","link":HARNETT_PROJECTS,"link_label":"Official county project data","dates":{"proposed":applied,"approved":approved,"construction_start":None,"completed":None}}
    return list(rows.values())
