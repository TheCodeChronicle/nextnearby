"""Join Durham's published meeting indexes and read docket identifiers."""
import json
import re
from datetime import date, timedelta
from urllib.parse import urlsplit
from urllib.error import HTTPError
from html.parser import HTMLParser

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


BOARDS = ("Board-of-Adjustment-BOA-10", "Historic-Preservation-Commission-HPC-5",
          "Joint-CityCounty-Planning-Committee-13", "Planning-Commission-PC-15")


def board_archive(pages, parse_center, today):
    """Index minutes only when a link is explicitly posted for that board and date."""
    rows, minutes = {}, {}
    for page in pages:
        published = set()
        class MinutesLinks(HTMLParser):
            def handle_starttag(self, tag, attrs):
                if tag != "a":
                    return
                href = dict(attrs).get("href") or ""
                try:
                    u = urlsplit(href)
                except ValueError:
                    return
                if u.netloc and (u.scheme != "https" or u.netloc.lower() != "www.durhamnc.gov"):
                    return
                if re.fullmatch(r"/AgendaCenter/ViewFile/Minutes/_\d{8}-\d+",u.path,re.I):
                    published.add(u.path.casefold())
        MinutesLinks().feed(page)
        for row in parse_center(page,CENTER):
            if not re.search("planning commission|board of adjustment|historic preservation|joint city-county",row["board"],re.I):
                continue
            rows[row["id"]]=row
            day=date.fromisoformat(row["meeting_date"])
            path=f"/AgendaCenter/ViewFile/Minutes/_{day:%m%d%Y}-{row['id']}"
            if day <= today and path.casefold() in published:
                minutes[path]=dict(date=row["meeting_date"],label=row["board"]+" minutes",
                                   url="https://www.durhamnc.gov"+path)
    return list(rows.values()), list(minutes.values())


def read(town, state, today, fetch, parse_center, parse_rss):
    ag = town["agendas"]
    errors = []
    denied = {}
    def source(name, url, parse):
        host = urlsplit(url).netloc
        if host and host in denied:
            errors.append(name)
            return []
        try:
            rows = parse(fetch(url).decode("utf-8","replace"))
            if not rows:
                raise ValueError("empty index")
            return rows
        except HTTPError as exc:
            if exc.code in (401,403,429) and host:
                denied[host] = exc.code
            print(f"Durham {name} unavailable: HTTP {exc.code}")
            errors.append(name)
            return []
        except (ValueError, KeyError, IndexError, TypeError, OSError) as exc:
            print(f"Durham {name} unavailable: {exc}")
            errors.append(name)
            return []
    rss = source("RSS",ag["feed"],lambda s:parse_rss(s,town["base"],ag["keywords"]))
    pages = []
    labels = dict(zip(BOARDS, ("board of adjustment", "historic preservation commission",
                               "joint city-county planning committee", "planning commission")))

    def index(page, expected):
        boards = {re.sub(r"\s*\([^)]*\)\s*$", "", row["board"]).strip().casefold()
                  for row in parse_center(page, CENTER)}
        return [page] if boards.intersection(expected) else []

    for board, label in labels.items():
        found = source(board, CENTER+"/"+board, lambda page: index(page, {label}))
        if not found:
            # CivicPlus also publishes a category search independent of the slug.
            cid = board.rsplit("-", 1)[1]
            errors.remove(board)
            found = source(board, CENTER+"/Search/?CIDs="+cid,
                           lambda page: index(page, {label}))
        pages.extend(found)
    if len(pages) < len(BOARDS):
        fallback = source("Agenda Center", CENTER, lambda page: index(page, labels.values()))
        if not fallback:
            errors.remove("Agenda Center")
            fallback = source("Agenda Center", CENTER+"/Search/?CIDs=10%2C5%2C13%2C15&dateRange=&dateSelector=&endDate=&startDate=&term=", lambda page: index(page, labels.values()))
        if fallback:
            pages.extend(fallback)
            for board, label in labels.items():
                if board in errors and index(fallback[0], {label}):
                    errors.remove(board)
    center, minutes=board_archive(pages,parse_center,today)
    if minutes:
        archive={x["url"]:x for x in state.get("minutes",[])+minutes}
        state["minutes"]=sorted(archive.values(),key=lambda x:x["date"],reverse=True)
        state["minutes_success"]=today.isoformat()
    state["minutes_checked"]=today.isoformat()
    state["minutes_coverage"]=("source_error" if any(name in errors for name in BOARDS)
                               else "available" if minutes else "empty_source")
    meetings = source("OnBase",ONBASE,lambda s:council(s,today))
    # Separate confirmed index availability from missing board coverage.
    # An accessible council index must not imply planning boards are recovered.
    state["durham_source_coverage"] = {
        "checked": today.isoformat(),
        "council": "unavailable" if "OnBase" in errors else "available",
        "boards": {label: ("unavailable" if board in errors else "available")
                   for board, label in labels.items()},
        "minutes": state["minutes_coverage"],
        "cached_minutes": len(state.get("minutes", [])),
    }
    state["agenda_access_denials"] = dict(sorted(denied.items()))
    return merge(rss,center,meetings,state["agendas"],today), errors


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


def linked_council(row, raw, fetch, text_fn):
    """Resolve a CivicPlus pointer sheet using only a single official OnBase meeting ID."""
    import subprocess
    import tempfile
    from pathlib import Path
    day = date.fromisoformat(row["meeting_date"])
    boards = {"Durham City Council Work Session": "Work Session Agenda",
              "Durham City Council Meeting": "Durham City Council Action Agenda"}
    board = row.get("board")
    if (board not in boards or not re.fullmatch(r"rss\d+", row["id"])
            or row["url"] != CENTER + f"/ViewFile/Agenda/_{day:%m%d%Y}-{row['id'][3:]}"
            or not raw.startswith(b"%PDF-") or len(raw) > 500000):
        raise ValueError("Unsupported council pointer sheet")
    with tempfile.TemporaryDirectory() as folder:
        pdf = Path(folder) / "pointer.pdf"
        pdf.write_bytes(raw)
        links = subprocess.run(["pdfinfo", "-url", str(pdf)], capture_output=True,
                               text=True, timeout=10, check=True).stdout
    ids = set(re.findall(r"(?m)^\s*1\s+Annotation\s+" + re.escape(ONBASE)
                         + r"Meetings/ViewMeeting\?id=([1-9][0-9]{0,7})&doctype=1[ \t]*$", links))
    if len(ids) != 1:
        raise ValueError("No unambiguous council link")
    mid = ids.pop()
    document = ONBASE + f"Documents/ViewAgenda?meetingId={mid}&type=agenda&doctype=1"
    text = text_fn(fetch(document))
    expected = f"{boards[board]} {day:%A, %B} {day.day}, {day.year} - "
    if not " ".join(text.split()).startswith(expected):
        raise ValueError("Council agenda identity mismatch")
    return dict(row, format="durham_council", file_url=document, pointer_url=row["url"],
                url=ONBASE + f"Meetings/ViewMeeting?doctype=1&id={mid}"), text


def document_reader(state, fetch):
    """Share index access restrictions with document retrieval for this run only."""
    denied = state.setdefault("agenda_access_denials", {})
    state["agenda_deferred_requests"] = 0

    def read_document(url):
        host = urlsplit(url).hostname
        if host in denied:
            state["agenda_deferred_requests"] += 1
            raise PermissionError("Document deferred after host access restriction")
        try:
            return fetch(url)
        except HTTPError as exc:
            if host and exc.code in (401, 403, 429):
                denied[host] = exc.code
            raise

    return read_document
