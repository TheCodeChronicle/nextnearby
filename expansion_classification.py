"""Conservative normalization of observed Cumberland source values."""
import re

ALIASES = {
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
