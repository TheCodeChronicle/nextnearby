import pytest
from compliance_gate import ingestion_decision, load

@pytest.mark.parametrize("asset,want", [
    ("NC Municipal Permits / Agendas / TRC PDFs", "ALLOWED_METADATA_ONLY"),
    ("City of Burlington GIS Datasets", "BLOCKED"),
    ("City of Charlotte Open Data (Floodplain sample)", "BLOCKED"),
    ("Harnett County ArcGIS Permits WebMap", "MANUAL_REVIEW"),
    ("Developer Brochures / News Articles", "MANUAL_REVIEW"),
    ("Something new", "BLOCKED"),
])
def test_decisions(asset, want):
    assert ingestion_decision(asset)["decision"] == want

def test_documents_need_review_and_registry_complete():
    assert ingestion_decision("NC Municipal Permits / Agendas / TRC PDFs", metadata_only=False)["decision"] == "MANUAL_REVIEW"
    assert len(load()) == 6 and all(r["attribution_required"] for r in load().values())
