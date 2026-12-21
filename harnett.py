"""Harnett County site plans and subdivision applications, scoped by reviewed case number."""
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from urllib.parse import urlencode
from zoneinfo import ZoneInfo
import json
import re
from source_retry import retry_source
from devmap import _day, fetch_json
from public_api import HARNETT_PROJECTS, merge_preserving

ROOT = Path(__file__).resolve().parent
BOUNDARIES = "https://gis.harnett.org/arcgis/rest/services/Boundaries/"
TOWNSHIPS = BOUNDARIES + "HC_Townships/MapServer/0"
CITIES = BOUNDARIES + "HC_Boundaries/MapServer/0"
FIELDS = "OBJECTID,PROJECT_NO,PROJECTTYPE,PROJECTSUBTYPE,PROJECT_NAME,STATUS,APPLIED,APPROVED,CLOSED,EXPIRED"
SCOPE = "PROJECTTYPE IN ('SITE PLAN','MUNICIPAL DEVELOPMENT') OR PROJECTSUBTYPE IN ('MAJOR PRELIMINARY','MAJOR FINAL')"


def inside(point, rings):
    x, y = point
    hit = False
    for ring in rings:
        for (a,b),(c,d) in zip(ring,ring[1:]):
            if (b > y) != (d > y) and x < a + (y-b)*(c-a)/(d-b):
                hit = not hit
    return hit


def representative(feature):
    """Midpoint of a wide interior span. Never use a parcel corner as a store address."""
    rings = (feature.get("geometry") or {}).get("rings", [])
    if not rings:
        return None
    ys = [y for ring in rings for x,y in ring]
    if not ys:
        return None
    spans = []
    for fraction in (0.5,0.25,0.75):
        y = min(ys)+(max(ys)-min(ys))*fraction
        xs = sorted(a+(y-b)*(c-a)/(d-b) for ring in rings for (a,b),(c,d) in zip(ring,ring[1:])
                    if (b>y)!=(d>y))
        spans.extend((b-a,(a+b)/2,y) for a,b in zip(xs[::2],xs[1::2]) if b>a)
    if not spans:
        return None
    _,x,y = max(spans)
    return (x,y) if -80<x<-78 and 35<y<36 and inside((x,y),rings) else None


def locate(point, boundaries, field):
    if not point:
        return None
    matches = {b["attributes"][field] for b in boundaries if b["attributes"][field]
               and inside(point,b["geometry"]["rings"])}
    return matches.pop() if len(matches)==1 else None


def query(layer, **params):
    return layer+"/query?"+urlencode(dict(params,f="json"))


def features(fetch,layer,fields,**params):
    response=fetch(query(layer,outFields=fields,outSR=4326,returnGeometry="true",
                         maxAllowableOffset="0.00002",**params))
    if response.get("exceededTransferLimit") or not response.get("features") or response.get("spatialReference",{}).get("wkid")!=4326:
        raise ValueError("Incomplete or invalid Harnett geometry response")
    return response["features"]


def download(fetch=fetch_json):
    where="APPLIED >= TIMESTAMP '2026-01-01 00:00:00' AND ("+SCOPE+")"
    ids=fetch(query(HARNETT_PROJECTS,where=where,returnIdsOnly="true")).get("objectIds")
    if not ids or len(ids)>10000 or len(ids)!=len(set(ids)) or not all(type(i)==int for i in ids):
        raise ValueError("Invalid Harnett inventory")
    data=[]
    for start in range(0,len(ids),80):
        batch=ids[start:start+80]
        rows=features(fetch,HARNETT_PROJECTS,FIELDS,objectIds=",".join(map(str,batch)))
        if sorted(i["attributes"]["OBJECTID"] for i in rows)!=sorted(batch):
            raise ValueError("Incomplete project response")
        data.extend(rows)
    boundaries=features(fetch,TOWNSHIPS,"TOWNSHIP_NAME",where="1=1")
    cities=features(fetch,CITIES,"CITY",where="1=1")
    if len({b["attributes"]["TOWNSHIP_NAME"] for b in boundaries})!=13 or not set(MUNICIPALITIES)<={c["attributes"]["CITY"] for c in cities}:
        raise ValueError("Boundary inventory changed")
    return data,boundaries,cities


MUNICIPALITIES = ("Angier","Coats","Dunn","Erwin","Lillington")
SLUGS = tuple(t.lower() for t in MUNICIPALITIES)+("harnett-county",)


def normalize(data,boundaries,cities,approved,today):
    by_case=defaultdict(list)
    for f in data:
        by_case[f["attributes"]["PROJECT_NO"]].append(f)
    out=defaultdict(list)
    pending={}
    for ref,parts in by_case.items():
        if ref not in approved:
            pending[ref]="Check new case or existing project"
            continue
        rule=approved[ref]
        attrs=parts[0]["attributes"]
        if any(any(f["attributes"][key]!=attrs[key] for key in FIELDS.split(",")[1:]) for f in parts):
            pending[ref]="Conflicting case attributes"
            continue
        if attrs["PROJECT_NAME"]!=rule["source_name"] or attrs["PROJECTSUBTYPE"]!=rule["subtype"]:
            pending[ref]="Name or type changed"
            continue
        points=[representative(f) for f in parts]
        areas={(locate(p,boundaries,"TOWNSHIP_NAME"),locate(p,cities,"CITY")) for p in points}
        if areas!={(rule["township"],rule["city"])} or not all(points):
            pending[ref]="Location requires review"
            continue
        stage=(attrs["STATUS"] or "").strip().lower()
        applied,granted=_day(attrs["APPLIED"]),_day(attrs["APPROVED"])
        if (not applied or applied>today.isoformat() or attrs["EXPIRED"] or
                stage not in {"under review","approved","denied","withdrawn","cancelled"} or
                (granted and (stage!="approved" or granted<applied or granted>today.isoformat()))):
            pending[ref]="Status or date conflict"
            continue
        slug=(rule["city"] or "Harnett County").lower().replace(" ","-")
        if slug not in SLUGS:
            pending[ref]="Outside configured scope"
            continue
        if attrs["CLOSED"] and stage=="under review":
            stage="Decision unconfirmed"
        x,y=sorted(points)[0]
        kind=rule["kind"]
        description=f'{rule["township"]} Township · {kind} · {ref}. County application status only. The marker represents the project area.'
        if stage=="Decision unconfirmed":
            description+=" The file has a closing date but still says under review."
        if granted:
            description+=" Approval applies to the recorded application."
        out[slug].append(dict(key="harnett:"+ref.lower(),name=rule["name"],number=ref,
            township=rule["township"],source_id=ref,source_adapter="harnett_gis",group=rule["group"],
            kind=kind,type=kind,status=stage,description=description,lat=round(y,6),lon=round(x,6),
            coordinate_source="Harnett County project polygon",verified_on=today.isoformat(),
            link=query(HARNETT_PROJECTS,where="PROJECT_NO='"+ref+"'",outFields=FIELDS,returnGeometry="false").replace("f=json","f=html"),
            link_label="County case "+ref,dates=dict(proposed=applied,approved=granted,construction_start=None,completed=None)))
    for ref in set(approved)-set(by_case):
        pending[ref]="Previously reviewed case absent"
    return out,pending


def pending_municipal_cases(data,boundaries,cities,approved):
    """List unreviewed public application identifiers by consistent municipal polygon."""
    grouped=defaultdict(list)
    for f in data:
        ref=f.get("attributes",{}).get("PROJECT_NO")
        if isinstance(ref,str) and re.fullmatch(r"[A-Z0-9-]{3,40}",ref) and ref not in approved:
            grouped[ref].append(f)
    cases=defaultdict(list)
    for ref,parts in grouped.items():
        points=[representative(f) for f in parts]
        if not all(points):
            continue
        matches={locate(point,cities,"CITY") for point in points}
        if len(matches)==1:
            city=next(iter(matches))
            if city in MUNICIPALITIES:
                cases[city.lower()].append(ref)
    return {slug:sorted(refs) for slug,refs in cases.items()}


def candidate_evidence(data,boundaries,cities,approved):
    """Non-personal public application fields for manual evidence review only."""
    refs=pending_municipal_cases(data,boundaries,cities,approved)
    out={}
    for slug,ids in refs.items():
        for ref in ids:
            parts=[f for f in data if f.get("attributes",{}).get("PROJECT_NO")==ref]
            attrs=parts[0]["attributes"]
            keys=("PROJECT_NAME","PROJECTSUBTYPE","STATUS","APPLIED","APPROVED","CLOSED","EXPIRED")
            if any(any(f["attributes"].get(k)!=attrs.get(k) for k in keys) for f in parts):
                continue
            townships={locate(representative(f),boundaries,"TOWNSHIP_NAME") for f in parts}
            if len(townships)!=1 or None in townships:
                continue
            out[ref]={"municipality":slug,"township":next(iter(townships)),
                "name":attrs.get("PROJECT_NAME"),"subtype":attrs.get("PROJECTSUBTYPE"),
                "status":attrs.get("STATUS"),"applied":_day(attrs.get("APPLIED")),
                "approved":_day(attrs.get("APPROVED")),"closed":_day(attrs.get("CLOSED")),
                "expired":bool(attrs.get("EXPIRED")),"review_state":"unreviewed",
                "source":query(HARNETT_PROJECTS,where="PROJECT_NO='"+ref+"'",outFields=FIELDS,returnGeometry="false").replace("f=json","f=html")}
    return out


def pending_municipal_counts(data,boundaries,cities,approved):
    return {slug:len(refs) for slug,refs in pending_municipal_cases(data,boundaries,cities,approved).items()}


def refresh(root=ROOT,fetch=fetch_json):
    today=datetime.now(ZoneInfo("America/New_York")).date()
    rules=json.loads((root/"harnett-cases.json").read_text())
    try:
        inventory=download(lambda url: retry_source(fetch,url)[0])
        rows,pending=normalize(*inventory,rules,today)
        candidate_cases=pending_municipal_cases(*inventory,rules)
        candidate_counts={slug:len(refs) for slug,refs in candidate_cases.items()}
        print("Municipal candidates requiring review:",candidate_cases)
        evidence=candidate_evidence(*inventory,rules)
        (root/"data"/"harnett-candidate-evidence.json").write_text(json.dumps({"checked":today.isoformat(),"cases":evidence},indent=2,sort_keys=True))
        if not any(rows.values()):
            raise ValueError("No verified matches")
        print("Harnett application checks:",sum(map(len,rows.values())),"matched.",pending)
    except Exception as exc:
        print("::warning::Harnett feed unavailable. Retaining cached records.",exc)
        rows=None
    for slug in SLUGS:
        folder=root/"data"/slug
        path=folder/"projects.json"
        previous=json.loads(path.read_text())
        state_path=folder/"state.json"
        state=json.loads(state_path.read_text())
        state["supplement_checked"]=today.isoformat()
        if rows is not None:
            state["supplement_pending_review"]=candidate_counts.get(slug,0)
            state["supplement_pending_case_ids"]=candidate_cases.get(slug,[])
        state["supplement_coverage"]="source_error" if rows is None else "review" if candidate_counts.get(slug,0) else "empty_source"
        if rows is not None and rows.get(slug):
            current=[r for r in rows[slug] if not previous.get(r["key"],{}).get("manual_review")]
            merged,_=merge_preserving(previous,current,today)
            path.write_text(json.dumps(merged,indent=2,sort_keys=True))
            state["supplement_coverage"]="available"
            state["supplement_success"]=today.isoformat()
        state_path.write_text(json.dumps(state,indent=2,sort_keys=True))


if __name__=="__main__":
    refresh()
