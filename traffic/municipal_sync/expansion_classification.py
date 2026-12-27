"""Conservative normalization of observed Cumberland source values."""
import re

ALIASES = {
    "cumberland county": "Cumberland County (county jurisdiction)",
    "county": "Cumberland County (county jurisdiction)",
    "unincorporated": "Cumberland County (unincorporated)",
    "city of fayetteville": "Fayetteville",
    "fayetteville": "Fayetteville",
    "hope mills": "Hope Mills",
    "town of hope mills": "Hope Mills",
    "eastover": "Eastover",
    "town of eastover": "Eastover",
    "spring lake": "Spring Lake",
    "stedman": "Stedman",
    "wade": "Wade",
    "falcon": "Falcon",
    "godwin": "Godwin",
    "linden": "Linden",
    "manchester": "Manchester",
}

def normalize_jurisdiction(value):
    if not isinstance(value,str):
        return None
    return ALIASES.get(" ".join(value.casefold().split()))

def classify(attributes):
    raw_status=attributes.get("STATUS")
    raw_type=attributes.get("TYPE")
    jurisdiction=normalize_jurisdiction(attributes.get("JURISDICTION"))
    status=raw_status.strip().upper() if isinstance(raw_status,str) else ""
    category=raw_type.strip().upper() if isinstance(raw_type,str) else ""
    return {"jurisdiction":jurisdiction,"source_status_code":status or None,
            "source_type_code":category or None,"stage":"unverified",
            "opening_verified":False,"publication_allowed":False,
            "review_flags":["source_status_definition_required","source_type_definition_required"]+
                ([] if jurisdiction else ["unknown_jurisdiction"])}


def classify_energov(attributes, source_id):
    """Stage review candidates using observed source labels, never infer opening."""
    def norm(value):
        return " ".join(value.casefold().split()) if isinstance(value, str) else ""
    kind = norm(attributes.get("TYPE"))
    status = norm(attributes.get("STATUS"))
    work = norm(attributes.get("WORK_CLASS") or attributes.get("WORKCLASS"))
    jurisdiction = normalize_jurisdiction(attributes.get("JURISDICTION"))
    city = normalize_jurisdiction(attributes.get("CITY"))
    flags = []
    if jurisdiction:
        if city and city != jurisdiction:
            flags.append("city_jurisdiction_difference")
    elif city:
        # Postal city is useful for investigation, not proof of municipal limits.
        flags.append("city_only_boundary_unverified")
    if norm(attributes.get("JURISDICTION")) and not jurisdiction:
        flags.append("unrecognized_source_jurisdiction")
    category = None
    stage = "unverified"
    excluded = status.startswith(("rejected", "denied", "refund", "withdrawn", "void")) or status in {"admin closed", "permit denied", "review expired", "transfer case", "transfer case to municipality", "stop work order"}
    if source_id == "cumberland-energov-plans":
        if kind in {"development review", "rezoning", "subdivision plat"} and work not in {"exempt plats", "lot line adjustment", "text amendment"}:
            category = {"development review":"development_review", "rezoning":"rezoning", "subdivision plat":"subdivision"}[kind]
        stage = {"approved":"planning_approved", "in review":"planning_review", "submitted":"planning_submitted", "submitted - online":"planning_submitted"}.get(status,"unverified")
        identifier = attributes.get("PLAN_NUM")
    elif source_id == "cumberland-energov-permits":
        if kind == "building (commercial)" and work in {"new construction","expansion","change of use/occupancy","change of use","commercial","multi-family (renovation/alteration/upfit)"}:
            category = "commercial_building"
        elif kind == "zoning permit (commercial)" and work in {"new construction","expansion","change of use/occupancy","change of use","commercial"}:
            category = "commercial_zoning"
        stage = {"issued":"permit_issued", "complete":"permit_complete", "release co":"occupancy_release_reported", "in review":"permit_review", "submitted":"permit_submitted", "submitted - online":"permit_submitted", "approved":"permit_approved"}.get(status,"unverified")
        identifier = attributes.get("PERMITNUMBER")
    else:
        raise ValueError("Unsupported EnerGov source")
    if not isinstance(identifier,str) or not identifier.strip():
        flags.append("missing_source_identifier")
        key = None
    else:
        key = source_id + ":" + identifier.strip().casefold()
    if not jurisdiction:
        flags.append("unknown_jurisdiction")
    if excluded:
        flags.append("excluded_source_status")
    if stage == "unverified":
        flags.append("unmapped_source_status")
    if not category:
        flags.append("outside_priority_categories")
    return {"source_key":key,"jurisdiction":jurisdiction,"provisional_city":city,"category":category,
            "stage":stage,"review_candidate":bool(key and category and not excluded and stage != "unverified"),
            "opening_verified":False,"publication_allowed":False,"review_flags":flags}


def stage_energov(rows, source_id):
    """Deduplicate equivalent source records; quarantine conflicting versions.

    Input rows are attributes from a single registered layer. Cross-source
    identities are deliberately kept separate pending corroborating evidence.
    """
    grouped = {}
    evidence = {}
    rejected = 0
    duplicates = 0
    conflicts = []
    for attributes in rows:
        result = classify_energov(attributes, source_id)
        key = result["source_key"]
        if key is None:
            rejected += 1
            continue
        grouped.setdefault(key, []).append(result)
        # A mailing city cannot establish a municipal boundary. Compare raw
        # source labels too, so two unmapped jurisdictions cannot look equal.
        def label(value):
            if value is None:
                return ""
            if not isinstance(value, str):
                return None
            return " ".join(value.casefold().split())
        signature = tuple(label(attributes.get(field)) for field in
                          ("TYPE","STATUS","WORKCLASS","WORK_CLASS","JURISDICTION"))
        evidence.setdefault(key, set()).add(signature)
    candidates = []
    for key, versions in sorted(grouped.items()):
        first = versions[0]
        if any(version != first for version in versions[1:]):
            differences = [field for field in ("stage", "category", "jurisdiction",
                "provisional_city", "review_candidate", "review_flags")
                if any(row[field] != first[field] for row in versions[1:])]
            if ("provisional_city" in differences and
                    set(differences) <= {"provisional_city", "review_flags"} and
                    len(evidence[key]) == 1 and None not in next(iter(evidence[key])) and
                    all(row["review_candidate"] for row in versions)):
                location_flags = {"city_only_boundary_unverified", "city_jurisdiction_difference"}
                common = [f for f in first["review_flags"] if f not in location_flags]
                if all([f for f in row["review_flags"] if f not in location_flags] == common
                       for row in versions):
                    candidates.append({**first, "provisional_city":None,
                        "review_flags":common + ["postal_city_conflict_manual_review"]})
                    continue
            holds = []
            if len(evidence[key]) != 1 or None in next(iter(evidence[key])):
                holds.append("source_labels_disagree_or_invalid")
            if not all(row["review_candidate"] for row in versions):
                holds.append("ineligible_version")
                for flag in ("excluded_source_status","unmapped_source_status","outside_priority_categories"):
                    if any(flag in row["review_flags"] for row in versions):
                        holds.append(flag)
            conflicts.append({"source_key":key, "differences":differences, "holds":holds, "reason":"conflicting_source_versions",
                              "publication_allowed":False})
            continue
        duplicates += len(versions)-1
        if first["review_candidate"]:
            candidates.append(first)
        else:
            rejected += 1
    return {"candidates":candidates,"conflicts":conflicts,
            "duplicate_count":duplicates,"rejected_count":rejected,
            "publication_allowed":False}
