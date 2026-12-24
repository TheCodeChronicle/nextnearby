"""Conservative review-only Harnett classification from observed project labels."""
from wake_classification import stage_rows

SUBDIVISIONS={"MAJOR FINAL","MAJOR PRELIMINARY","MAJOR SUBDIVISION","MINOR WITH IMPROVEMENTS","MINOR WITHOUT IMPROVEMENTS"}
STAGES={"APPROVED":"planning_approved","UNDER REVIEW":"planning_review"}

def classify(row):
    case=row.get("PROJECT_NO")
    if not isinstance(case,str) or not case.strip():
        return None
    kind=row.get("PROJECTTYPE")
    subtype=row.get("PROJECTSUBTYPE")
    status=row.get("STATUS")
    category=None
    if kind=="SUBDIVISION" and subtype in SUBDIVISIONS:
        category="subdivision"
    elif kind=="MUNICIPAL DEVELOPMENT" and subtype=="MUNICIPAL DEVELOPMENT RESIDENTIAL":
        category="residential_review"
    elif kind in {"SITE PLAN","PRE DEVELOPMENT"} and subtype=="COMMERCIAL SITE PLAN":
        category="commercial_review"
    elif kind=="SITE PLAN" and subtype=="MINOR SITE PLAN":
        category="development_review"
    stage=STAGES.get(status,"unverified")
    return {"source_key":"harnett-planning-projects:"+case.strip().casefold(),
        "source_id":"harnett-planning-projects","source_status":status,
        "source_category":kind,"source_subcategory":subtype,"category":category,
        "stage":stage,"review_candidate":bool(category and stage!="unverified"),
        "opening_verified":False,"publication_allowed":False}

def stage(rows):
    return stage_rows([classify(r) for r in rows])
