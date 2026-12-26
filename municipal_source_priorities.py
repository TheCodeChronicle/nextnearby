"""Offline municipal source integration priorities. Never publish unreviewed leads."""
import json
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent

def read(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}

def candidates(root=ROOT):
    rows = []
    for path in sorted((root / "towns").glob("*.json")):
        town = read(path)
        slug = town["slug"]
        state = read(root / "data" / slug / "state.json")
        records = read(root / "data" / slug / "projects.json")
        for kind in ("agendas", "projects"):
            config = town.get(kind, {})
            coverage = state.get("project_coverage", "unknown") if kind == "projects" else (
                "source_error" if state.get("agenda_errors") else
                "available" if state.get("agenda_result_count") else "unknown")
            disconnected = config.get("type", "none") == "none"
            metadata = bool(config.get("metadata_only"))
            if kind == "agendas" and state.get("agenda_checked") and not state.get("agenda_result_count") and coverage != "source_error":
                coverage = "empty_source"
            if not (disconnected or metadata or coverage in ("source_error", "unknown", "empty_source")):
                continue
            links = []
            display = town.get("display", {})
            primary = display.get("agenda_center" if kind == "agendas" else "map_page")
            options = [("Configured reference", primary)] + list(display.get("research_links", []))
            seen = set()
            for label, url in options:
                if not isinstance(url, str):
                    continue
                try:
                    u = urlsplit(url)
                    safe = u.scheme == "https" and u.hostname and not u.username and not u.password
                except ValueError:
                    safe = False
                if safe and url not in seen:
                    seen.add(url)
                    links.append({"label": label, "url": url})
            rows.append({"slug": slug, "town": town["name"], "county": town.get("county"),
                         "source": kind, "adapter": config.get("type", "none"),
                         "reason": "not_connected" if disconnected else "source_error" if coverage == "source_error" else "metadata_only" if metadata else "empty_source" if coverage == "empty_source" else "not_verified",
                         "recorded_coverage": coverage,
                         "last_checked": state.get("agenda_checked" if kind == "agendas" else "project_checked"),
                         "last_success": state.get("agenda_success" if kind == "agendas" else "project_success"),
                         "record_count": len(records), "candidate_links": links})
    # Catalog-only municipalities must appear in the onboarding queue too.
    configured = {p.stem for p in (root / "towns").glob("*.json")}
    for key, place in read(root / "regions.json").get("places", {}).items():
        slug = key.removeprefix("nc-")
        if place.get("type") != "municipality" or slug in configured:
            continue
        for kind in ("agendas", "projects"):
            rows.append({"slug": slug, "town": place["name"], "county": place.get("primary_county"),
                         "source": kind, "adapter": "none", "reason": "not_onboarded",
                         "recorded_coverage": "unknown", "last_checked": None, "last_success": None,
                         "record_count": len(read(root / "data" / slug / "projects.json")),
                         "candidate_links": []})
    return sorted(rows, key=lambda r: (r["record_count"], r["slug"], r["source"]))

def shared_sources(rows):
    """Group exact official Cumberland planning references once; retain town attribution for review."""
    host = "www.cumberlandcountync.gov"
    prefix = "/departments/planning-group/planning-and-inspections/"
    allowed = {prefix + "public-notices", prefix + "boards/planning-board",
               prefix + "boards/planning-board/joint-planning-board-calendar"}
    grouped = {}
    for row in rows:
        if row["county"] != "Cumberland":
            continue
        for link in row["candidate_links"]:
            u = urlsplit(link["url"])
            if u.scheme != "https" or u.netloc != host or u.path.rstrip("/") not in allowed or u.query or u.fragment:
                continue
            key = "https://" + host + u.path.rstrip("/")
            item = grouped.setdefault(key, {"url": key, "towns": set(), "purpose": "Planning notice discovery only"})
            item["towns"].add(row["slug"])
    return [dict(item, towns=sorted(item["towns"]), review_required=True)
            for _, item in sorted(grouped.items())]

def report(root=ROOT):
    rows = candidates(root)
    counties = {}
    for row in rows:
        county = row["county"] or "Unknown"
        item = counties.setdefault(county, {"towns": set(), "reasons": Counter(), "without_candidate_links": 0})
        item["towns"].add(row["slug"])
        item["reasons"][row["reason"]] += 1
        item["without_candidate_links"] += not bool(row["candidate_links"])
    summary = {county: {"town_count": len(item["towns"]), "source_count": sum(item["reasons"].values()),
                        "reasons": dict(item["reasons"]), "without_candidate_links": item["without_candidate_links"]}
               for county, item in sorted(counties.items())}
    # Summarize known configuration gaps without claiming live endpoint health.
    reason_counts = dict(sorted(Counter(row["reason"] for row in rows).items()))
    source_counts = dict(sorted(Counter(row["source"] for row in rows).items()))
    town_counts = Counter(row["slug"] for row in rows)
    return {"scope": "Offline configuration audit; candidate links are not verified feeds.",
            "publication_allowed": False, "priority_count": len(rows), "county_summary": summary,
            "configuration_health": {"scope": "Recorded state and configuration only; not a live availability check.",
                                     "municipalities_affected": len(town_counts),
                                     "reason_counts": reason_counts, "source_counts": source_counts,
                                     "without_candidate_links": sum(not row["candidate_links"] for row in rows)},
            "priorities": rows, "shared_sources": shared_sources(rows)}

if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
