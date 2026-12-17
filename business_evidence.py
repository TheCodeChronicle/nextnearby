"""Evidence grouping: never merge locations on brand alone."""
import re
from business_names import title_mentions, normalize

def canonical(value):
    return re.sub(r"[^a-z0-9]+"," ",normalize(value)).strip()

def exact_reference(record):
    return canonical(record.get("number") or record.get("source_id"))

def location(record):
    # Only explicit site-address fields, never applicant/mailing addresses.
    return canonical(record.get("site_address") or record.get("project_address"))

def related(a,b):
    if a.get("group")!="business" or b.get("group")!="business":
        return False
    if not a.get("link") or not b.get("link"):
        return False
    ref_a,ref_b=exact_reference(a),exact_reference(b)
    if ref_a and ref_a==ref_b and canonical(a.get("name"))==canonical(b.get("name")):
        return True
    la,lb=location(a),location(b)
    return bool(la and la==lb and set(title_mentions(a)) & set(title_mentions(b)))

def evidence_groups(records):
    # Complete-link clustering avoids accidental transitive location merges.
    groups=[]
    for record in records:
        matches=[g for g in groups if all(related(record,p) for p in g)]
        if len(matches)==1:
            matches[0].append(record)
        else:
            groups.append([record])
    return groups

def opening_label(record):
    # No automatic open status from permits or development milestones.
    if record.get("manual_review") and record.get("verified_on") and record.get("link") and record.get("status") == "Open":
        return "Opening evidence checked " + record["verified_on"]
    return "Business opening not independently verified"
