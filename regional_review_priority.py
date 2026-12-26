"""Prioritize regional document metadata for human development review.

Only labels and URLs are examined. No claim of document-content extraction,
project identity, approval, opening, or verified jurisdiction is made.
"""
import re
from collections import Counter

CASE = re.compile(r"\b(?:ZON-\d{2}-\d{4}|R\d{2}-\d{4}|RZ-\d{2}-\d{2,4}|PLAN\d{4}-\d{4}|SUP?-\d{4}-\d{3})\b", re.I)
TERMS = {
    "rezoning": r"\brezon(?:ing|e|ed)\b|\bzoning amendment\b",
    "subdivision": r"\bsubdivision\b|\bpreliminary plat\b|\bfinal plat\b",
    "site_plan": r"\bsite[\s_-]+plan\b",
    "permit": r"\bspecial[\s_-]+use\b|\bconditional[\s_-]+use\b",
    "hearing": r"\bpublic[\s_-]+hearing\b",
    "planning": r"\bplanning[\s_-]+board\b",
}

def prioritize(report):
    if report.get("publication_allowed") is not False:
        raise ValueError("Expected review-only input")
    rows = []
    for original in report["records"]:
        if original.get("review_status") != "pending_manual_review" or original.get("jurisdiction") is not None:
            raise ValueError("Unexpected review state")
        row = dict(original)
        metadata = str(row.get("label", "")) + " " + str(row.get("url", ""))
        refs = sorted({m.upper() for m in CASE.findall(metadata)})
        signals = sorted(k for k,v in TERMS.items() if re.search(v, metadata, re.I))
        priority = "high" if refs or set(signals) & {"rezoning","subdivision","site_plan","permit"} else "medium" if signals else "standard"
        row.update(metadata_case_candidates=refs, metadata_signals=signals,
                   review_priority=priority, evidence_scope="link_metadata_only",
                   document_contents_reviewed=False)
        rows.append(row)
    rank = {"high":0,"medium":1,"standard":2}
    rows.sort(key=lambda r:(rank[r["review_priority"]],r["url"]))
    return dict(report, records=rows, review_priorities=dict(Counter(r["review_priority"] for r in rows)))
