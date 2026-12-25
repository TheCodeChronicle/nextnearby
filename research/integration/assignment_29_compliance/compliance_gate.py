"""Deny-by-default ingestion gate. Public access is not permission for commercial reuse.

This is an engineering control, not legal advice.
"""
from __future__ import annotations
import csv
from pathlib import Path
from typing import Dict

REGISTRY = Path(__file__).with_name("compliance_registry.csv")

def load(path: Path = REGISTRY) -> Dict[str, Dict[str, str]]:
    with open(path, newline="", encoding="utf-8") as fh:
        return {r["asset_class"]: r for r in csv.DictReader(fh)}

def ingestion_decision(asset_class: str, metadata_only: bool = True, path: Path = REGISTRY) -> Dict[str, str]:
    row = load(path).get(asset_class)
    if row is None:
        return {"decision": "BLOCKED", "reason": "unregistered source"}
    risk, legal = row["commercial_risk"].strip().upper(), row["legal_review_required"].strip().upper()
    if "NONCOMMERCIAL" in row["known_terms"].upper().replace("-", "") or risk.startswith("HIGH"):
        return {"decision": "BLOCKED", "reason": "non-commercial or high-risk terms; legal review required"}
    if risk.startswith("LOW") and legal.startswith("NO") and metadata_only:
        return {"decision": "ALLOWED_METADATA_ONLY", "reason": "factual metadata with attribution"}
    return {"decision": "MANUAL_REVIEW", "reason": row["legal_review_required"]}
