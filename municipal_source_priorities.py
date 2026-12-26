"""Offline municipal source integration priorities. Never publish unreviewed leads."""
import json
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
            if not (disconnected or metadata or coverage == "source_error"):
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
                         "reason": "not_connected" if disconnected else "source_error" if coverage == "source_error" else "metadata_only",
                         "record_count": len(records), "candidate_links": links})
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

if __name__ == "__main__":
    rows = candidates()
    print(json.dumps({"scope": "Offline configuration audit; candidate links are not verified feeds.", "priorities": rows, "shared_sources": shared_sources(rows)}, indent=2))
