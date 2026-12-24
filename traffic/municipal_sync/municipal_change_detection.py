"""Compare current review candidates with a prior snapshot without modifying either."""
from collections import Counter

FIELDS=("source_id","jurisdiction","provisional_city","category","stage","review_flags")

def index(rows):
    result={}
    for row in rows:
        key=row.get("source_key")
        if not isinstance(key,str) or not key or key in result:
            raise ValueError("Missing or duplicate source identifier")
        if any(field not in row for field in FIELDS):
            raise ValueError("Incomplete comparison record")
        flags=row["review_flags"]
        if not isinstance(flags,list) or any(not isinstance(f,str) for f in flags):
            raise ValueError("Invalid review flags")
        result[key]=row
    return result

def compare(current, previous):
    """Missing records are not closures or deletions; source scopes may differ."""
    incoming,stored=index(current),index(previous)
    added=[];changed=[];unchanged=[];not_observed=[]
    counts=Counter()
    for key,row in sorted(incoming.items()):
        prior=stored.get(key)
        if prior is None:
            added.append(key)
            continue
        fields=[]
        for f in FIELDS:
            a,b=row[f],prior[f]
            if f=="review_flags":
                a,b=sorted(set(a)),sorted(set(b))
            if a!=b:
                fields.append(f)
        if "source_id" in fields:
            raise ValueError("Source identity mismatch")
        if fields:
            changed.append({"source_key":key,"changed_fields":fields,
                "review_required":True,"publication_allowed":False})
            counts.update(fields)
        else:
            unchanged.append(key)
    not_observed=sorted(stored.keys()-incoming.keys())
    return {"new":added,"changed":changed,"unchanged":unchanged,
        "not_observed":not_observed,"changed_field_counts":dict(counts),
        "publication_allowed":False}
