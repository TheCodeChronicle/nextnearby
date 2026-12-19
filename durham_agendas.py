"""Join Durham's published meeting indexes and read docket identifiers."""
import json
import re
from datetime import date, timedelta

ONBASE = "https://cityordinances.durhamnc.gov/OnBaseAgendaOnline/"
CENTER = "https://www.durhamnc.gov/AgendaCenter"


def council(page, today):
    raw = page.split("showSearchResults(new SearchResults(", 1)[1]
    meetings = json.JSONDecoder().raw_decode(raw)[0]["Meetings"]
    rows = []
    for m in meetings:
        if not m.get("IsAgendaAvailable") or "cancel" in m["Name"].lower():
            continue
        day = date.fromisoformat(m["Time"][:10])
        if not today-timedelta(days=90) <= day <= today+timedelta(days=90):
            continue
        mid = int(m["ID"])
        rows.append(dict(id=f"onbase{mid}", title=m["Name"], board="Durham City Council Work Session"
                         if "work session" in m["Name"].lower() else "Durham City Council Meeting",
                         meeting_date=day.isoformat(), time=m["Time"][11:16],
                         url=ONBASE+f"Meetings/ViewMeeting?doctype=1&id={mid}",
                         file_url=ONBASE+f"Documents/ViewAgenda?meetingId={mid}&type=agenda&doctype=1",
                         format="durham_council"))
    return rows


def identity(row):
    return row["meeting_date"], "work session" in row["board"].lower()


def merge(rss, center, onbase, history, today):
    """Keep RSS IDs across successive runs, even after a meeting leaves the RSS window."""
    result = {a["id"]:dict(a) for a in rss}
    previous = {identity(a):a["id"] for a in [*history.values(), *rss]
                if a["id"].startswith("rss") and "city council" in a["board"].lower()}
    for a in center:
        if not today-timedelta(days=90) <= date.fromisoformat(a["meeting_date"]) <= today+timedelta(days=90):
            continue
        if re.search(r"cancel|training|minutes only",a["title"],re.I):
            continue
        if not re.search(r"planning commission|board of adjustment|historic preservation commission|joint city-county planning",a["board"],re.I):
            continue
        key = "rss"+a["id"]
        result.setdefault(key,dict(a,id=key,listing_url=CENTER+"/PreviousVersions/"+a["id"]))
    for a in onbase:
        other = previous.get(identity(a))
        key = a["id"]
        if other and "special" not in a["title"].lower():
            result.pop(other,None)
            if key not in history:
                key = other
        result[key] = dict(a,id=key)
    for row in result.values():
        row.setdefault("format","durham_board")
    return list(result.values())


def read(town, history, today, fetch, parse_center, parse_rss):
    ag = town["agendas"]
    errors = []
    def source(name, url, parse):
        try:
            rows = parse(fetch(url).decode("utf-8","replace"))
            if not rows:
                raise ValueError("empty index")
            return rows
        except (ValueError, KeyError, IndexError, TypeError, OSError) as exc:
            print(f"Durham {name} unavailable: {exc}")
            errors.append(name)
            return []
    rss = source("RSS",ag["feed"],lambda s:parse_rss(s,town["base"],ag["keywords"]))
    center = source("Agenda Center",CENTER,lambda s:parse_center(s,CENTER))
    meetings = source("OnBase",ONBASE,lambda s:council(s,today))
    return merge(rss,center,meetings,history,today), errors


def cases(text, council_document=False):
    """Exclude attachment repeats and use actual PR numbers for council actions."""
    found = {}
    def add(key, title, kind, address=None):
        found.setdefault(key,dict(case=key, title=" ".join(title.split()), context=kind,
                                  address=address, acres=None, pins=[]))
    if council_document:
        blocks = re.split(r"(?m)^\s*\d+\.\s+",text)
        for block in blocks:
            heading = re.match(r"(Consolidated Annexation|Zoning Map Change)\s*[–—-]\s*([^\n]+)",block,re.I)
            ref = re.search(r"\(PR#\s*(\d+)\)",block)
            if heading and ref:
                add("PR "+ref[1], heading[2], heading[1])
    else:
        for m in re.finditer(r"(?m)^\s*[a-z]\.\s+([^\n]+?)\s*\(((?:Z|TC)\d{7}[A-Z]?)\)",text):
            add(m[2],m[1],"Zoning map change" if m[2].startswith("Z") else "Text amendment")
        for m in re.finditer(r"(?m)^\s*[a-z]\.\s+(COA\d{7})\s*[–—-]\s*(.+?)\s+[–—-]\s+",text):
            add(m[1],m[2],"Historic preservation review",m[2])
        for m in re.finditer(r"(?m)^\s*(B\d{7})\s*[–—-]\s*(City|County):([^\f]{1,800}?)(?=Attachment:|\n\s*B\d{7}|\Z)",text):
            address = re.search(r"located at (.{1,130}?) (?:zoned|within|in the)", " ".join(m[3].split()),re.I)
            add(m[1],address[1] if address else m[2]+" adjustment request","Board of Adjustment · "+m[2],
                address[1] if address else None)
    return list(found.values())
