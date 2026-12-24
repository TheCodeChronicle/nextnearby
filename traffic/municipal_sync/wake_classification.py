"""Review-only classification of observed Wake-area planning labels."""
STATUS={"Approved":"planning_approved","In Review":"planning_review","Submitted":"planning_submitted","Submitted - Online":"planning_submitted"}
CATEGORY={
 "wake-county-development":{"Construction":"subdivision","Final":"subdivision","Preliminary":"subdivision"},
 "raleigh-development-plans":{"DSLC - Administrative Site Review [ASR]":"development_review","DSLC - Preliminary Subdivision":"subdivision"},
 "cary-development-plans":{"Food & Beverage Service":"restaurant_review","Retail Sales & Service":"retail_review","Office":"office_review","Household Living":"residential_review","Public Accommodation":"accommodation_review","Warehouse & Freight Movement":"industrial_review","Manufacturing & Production":"industrial_review","Financial Institution":"commercial_review","Hospital":"medical_review","Day Care":"childcare_review","Recreation/Entertainment, Indo":"entertainment_review","Recreation/Entertainment, Outd":"entertainment_review"},
}
def classify(source,row,identifier,status,category):
    raw_id=row.get(identifier)
    if not isinstance(raw_id,str) or not raw_id.strip():
        return None
    raw_status=row.get(status)
    raw_category=row.get(category)
    stage=STATUS.get(raw_status,"unverified")
    kind=CATEGORY[source].get(raw_category)
    return {"source_key":source+":"+raw_id.strip().casefold(),"source_id":source,
            "source_status":raw_status,"source_category":raw_category,"stage":stage,
            "category":kind,"review_candidate":bool(kind and stage!="unverified"),
            "opening_verified":False,"publication_allowed":False}
def stage_rows(rows):
    grouped={}
    missing=0
    for row in rows:
        if row is None:
            missing+=1
            continue
        grouped.setdefault(row["source_key"],[]).append(row)
    candidates=[]
    conflicts=excluded=duplicates=0
    for key,versions in sorted(grouped.items()):
        if any(v!=versions[0] for v in versions[1:]):
            conflicts+=1
            continue
        duplicates+=len(versions)-1
        if versions[0]["review_candidate"]:
            candidates.append(versions[0])
        else:
            excluded+=1
    return {"candidates":candidates,"conflicting_cases":conflicts,"duplicate_rows":duplicates,
            "excluded_cases":excluded,"missing_case_ids":missing,"publication_allowed":False}
