"""Towns that post agenda PDFs on one web page with the meeting date in the file name
(e.g. ORC_9.21.26_Agenda.pdf, ORC_April_21_2025_Agenda.pdf). Names with no resolvable year are skipped."""
import html
import re
import urllib.parse
from datetime import date

MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
HREF_RE = re.compile(r"""\bhref\s*=\s*["']([^"'<>]+?\.pdf(?:[?#][^"'<>]*)?)["']""", re.I)
NUM_RE = re.compile(r"(?<!\d)(\d{1,2})\.(\d{1,2})\.(\d{2}|\d{4})(?!\d)")
WORD_RE = re.compile(r"(?i)(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*[_ \-]*(\d{1,2})(?:st|nd|rd|th)?[_ ,\-]+(20\d{2})")


def name_date(name):
    iso = re.search(r"(?<!\d)(20\d\d)[_.-](\d\d)[_.-](\d\d)(?!\d)", name)
    compact = re.search(r"(?i)agenda[_ -]?(\d\d)(\d\d)(\d\d)(?!\d)", name)
    try:
        if iso:
            return date(*map(int, iso.groups())).isoformat()
        if compact:
            m, d, y = map(int, compact.groups())
            return date(2000+y, m, d).isoformat()
    except ValueError:
        return None
    m = NUM_RE.search(name)
    if m:
        y = int(m.group(3))
        parts = (y + 2000 if y < 100 else y, int(m.group(1)), int(m.group(2)))
    else:
        m = WORD_RE.search(name)
        if not m:
            return None
        parts = (int(m.group(3)), MONTHS[m.group(1).lower()], int(m.group(2)))
    try:
        return date(*parts).isoformat()
    except ValueError:
        return None


def dunn_documents(page, board):
    """Dunn's legacy Word agendas supply meeting metadata only."""
    pattern = r"""href\s*=\s*["'](?:https?://(?:www\.)?cityofdunn\.org)?(/downloads/(agenda-(\d{1,2})-(\d{1,2})-(20\d{2}|\d{2})(?:-[a-z0-9._-]*)?\.(?:docx?|pdf)))["']"""
    result = []
    for path, name, month, day, year in re.findall(pattern, page, re.I):
        try:
            meeting = date(int(year) + (2000 if len(year)==2 else 0),int(month),int(day)).isoformat()
        except ValueError:
            continue
        label = board + (" Work Session" if "-ws." in name.lower() else "")
        result.append(dict(id="dunn-"+name.lower(), board=label, meeting_date=meeting,
                           title=label+" "+meeting, url="https://www.cityofdunn.org"+path,
                           metadata_only=not name.lower().endswith(".pdf")))
    return result


def listings(page, base, board="Board of Commissioners"):
    out, seen = [], set()
    for href in HREF_RE.findall(page):
        name = urllib.parse.unquote(urllib.parse.urlsplit(html.unescape(href)).path).rsplit("/", 1)[-1]
        folder = urllib.parse.urlsplit(href).path.lower().split("/")[:-1]
        if ("agenda" not in name.lower() and "agenda" not in folder) or "minutes" in name.lower():
            continue
        d = name_date(name.replace("-", ".") if "agenda" in folder else name)
        url = urllib.parse.urljoin(base + "/", html.unescape(href).replace(" ", "%20"))
        # The signed minutes and the PDF heading agree despite the municipal filename.
        if urllib.parse.urlsplit(url).hostname == "www.coatsnc.org" and name == "2062.10.29_TOC_BOC_Special Meeting_Agenda.pdf":
            d = "2026-10-29"
        if urllib.parse.urlsplit(url).scheme not in ("https", "http"):
            continue
        if not d or url in seen:
            continue
        seen.add(url)
        b = f"{board} Special Meeting" if "special" in name.lower() else board
        out.append({"id": "pl" + re.sub(r"\W+", "", name.lower())[:40], "board": b, "meeting_date": d,
                    "title": f"{b} {d}", "url": url})
    return out


def upcoming(items, today):
    return sorted(({"date": a["meeting_date"], "time": None, "title": a["board"], "board": a["board"],
                    "url": a["url"], "canceled": False} for a in items if a["meeting_date"] >= today.isoformat()),
                  key=lambda m: m["date"])


def harnett_packets(page, board):
    """Parse public Laserfiche document links. Ignore login pages and foreign links."""
    from html.parser import HTMLParser

    packets = {}

    class Archive(HTMLParser):
        href = None

        def handle_starttag(self, tag, attrs):
            if tag == "a":
                self.href = dict(attrs).get("href")
                self.parts = []

        def handle_data(self, data):
            if self.href:
                self.parts.append(data)

        def handle_endtag(self, tag):
            if tag != "a" or not self.href:
                return
            target = urllib.parse.urlsplit(urllib.parse.urljoin("https://treefree.harnett.org/WebLink/", self.href))
            self.href = None
            if target.netloc != "treefree.harnett.org" or target.path.lower() != "/weblink/docview.aspx":
                return
            args = urllib.parse.parse_qs(target.query)
            key = args.get("id", [""])[0]
            title = " ".join("".join(self.parts).split())
            day = name_date(title)
            if not (key.isdecimal() and args.get("repo")==["HarnettCounty"] and day and "meeting" in title.lower()):
                return
            packets[key] = dict(id="lf"+key, board=board, meeting_date=day, title=title,
                                url="https://treefree.harnett.org/WebLink/DocView.aspx?dbid=0&id="+key+"&repo=HarnettCounty")

    Archive().feed(page)
    return sorted(packets.values(), key=lambda p:p["meeting_date"], reverse=True)


def minutes_archive(page, base, town, today):
    """Index dated municipal minutes separately from upcoming agendas."""
    origin = urllib.parse.urlsplit(base)
    found = {}
    for href in HREF_RE.findall(page):
        url = urllib.parse.urljoin(base + "/", html.unescape(href).replace(" ", "%20"))
        parsed = urllib.parse.urlsplit(url)
        if parsed.scheme != "https" or parsed.netloc != origin.netloc:
            continue
        path = urllib.parse.unquote(parsed.path)
        name = path.rsplit("/",1)[-1]
        if town == "eastover" and "minutes" in name.lower():
            match = re.match(r"^(20\d\d)-(\d{1,2})-(\d{1,2})-", name)
            try:
                stamp = date(*map(int,match.groups())).isoformat() if match else None
            except ValueError:
                continue
        elif town == "stedman" and path.startswith("/wp-content/uploads/") and not parsed.query and not parsed.fragment:
            if not re.fullmatch(r"[a-zA-Z0-9_. -]+\.pdf",name) or ".." in name:continue
            if not re.search(r"minutes|regular-meeting|all-documents",name,re.I) or re.search(r"cancel|notice|rescheduled",name,re.I):continue
            stamp=name_date(name)
        elif town == "wade" and "/meeting minutes/" in path.lower():
            stamp = name_date(name)
        elif town == "falcon" and name.lower().startswith("board-meeting-"):
            stamp = name_date(name)
        else:
            continue
        if stamp and stamp <= today.isoformat():
            label = "Work session" if "work-session" in name.lower() else "Board minutes"
            if town=="stedman":label="Board meeting documents"
            found[url] = dict(date=stamp,label=label,url=url)
    return sorted(found.values(),key=lambda r:(r["date"],r["url"]),reverse=True)


def harnett_planning(page,base):
    """The county names the month in the PDF URL and prints the day in the paragraph."""
    found = []
    for paragraph in re.findall(r"<p\b[^>]*>(.*?)</p>",page,re.I|re.S):
        text = " ".join(html.unescape(re.sub(r"<[^>]+>"," ",paragraph)).split())
        stamp = name_date(text)
        if not stamp:
            continue
        for href in HREF_RE.findall(paragraph):
            url = urllib.parse.urljoin(base,html.unescape(href))
            parsed = urllib.parse.urlsplit(url)
            if parsed.netloc != urllib.parse.urlsplit(base).netloc or parsed.scheme != "https":
                continue
            if not re.search(r"/pb-agenda-",parsed.path,re.I):
                continue
            found.append(dict(id="hc-pb-"+stamp,meeting_date=stamp,board="Planning Board",
                              title="Planning Board "+stamp,url=url))
    return found


def planning_refs(text, county=False):
    """Return explicit docket numbers only. Supporting exhibits are not new projects."""
    pattern = r"\bPLAN\d{4}-\d{4}\b" if county else r"\b(?:ZT-\d{2,4}-\d{2}-\d{3}|SU[P]?-\d{4}-\d{3})\b"
    refs = sorted(set(re.findall(pattern,text.upper())))
    return [dict(case=ref,address=None,acres=None,pins=[],
                 context="Referenced in a meeting packet. See the source for the decision.") for ref in refs]


def carthage_packets(page, base):
    """Index the town's board packets, retaining amendments in preference to originals."""
    import hashlib
    packets = {}
    for raw in HREF_RE.findall(page):
        url = urllib.parse.urljoin(base, html.unescape(raw))
        parts = urllib.parse.urlsplit(url)
        if parts.scheme != "https" or parts.netloc != "www.townofcarthage.org":
            continue
        path = urllib.parse.unquote(parts.path).lower()
        name = path.split("/")[-1]
        if "minutes" in name or "cancel" in name or not ("agenda" in name or "packet" in name):
            continue
        if "/planning-board/agendas/" in path:
            board = "Planning Board"
        elif "/boc-files/" in path:
            board = "Board of Commissioners"
        else:
            continue
        day = name_date(name.replace("-", "."))
        if day is None:
            day = name_date(name)
        if not day:
            continue
        if "special" in name:
            board += " Special Meeting"
        elif "budget" in name:
            board += " Budget Meeting"
        key = "carthage-" + hashlib.sha256((board + day).encode()).hexdigest()[:20]
        if key not in packets or "amended" in name:
            packets[key] = dict(id=key, meeting_date=day, board=board, title=f"{board} {day}",
                                url=url, metadata_only=True)
    return sorted(packets.values(), key=lambda row: row["meeting_date"], reverse=True)


def pinebluff_header(pdf):
    """Read only the first page. These scanned agendas have no embedded text."""
    import subprocess
    if not pdf.startswith(b"%PDF-") or len(pdf) > 12000000:
        raise ValueError("Unexpected agenda file")
    image = subprocess.run(["pdftoppm", "-singlefile", "-scale-to", "1450", "-png", "-"],
                           input=pdf, capture_output=True, check=True, timeout=25).stdout
    return subprocess.run(["tesseract", "stdin", "stdout"], input=image, capture_output=True,
                          check=True, timeout=35).stdout.decode(errors="replace")


def pinebluff_meeting_date(text):
    """Only accept an official regular-board agenda header, never a body date."""
    header = " ".join(text.upper().split())[:240]
    match = re.search(r"TOWN OF PINEBLUFF REGULAR MEETING OF THE BOARD [0-9: .APM]+ ([A-Z]+ \d{1,2}[.,] 20\d\d) AGENDA", header)
    return name_date(match.group(1).replace(".", ",")) if match else None


def pinebluff_full_text(pdf):
    """Bounded OCR for short official agendas; reject incomplete scans."""
    import subprocess
    import tempfile
    from pathlib import Path
    if not pdf.startswith(b"%PDF-") or len(pdf) > 12000000:
        raise ValueError("Unexpected agenda file")
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "agenda.pdf"
        source.write_bytes(pdf)
        info = subprocess.run(["pdfinfo", str(source)], capture_output=True, text=True,
                              check=True, timeout=10).stdout
        match = re.search(r"^Pages:\s+(\d+)", info, re.M)
        pages = int(match.group(1)) if match else 0
        if not 1 <= pages <= 5:
            raise ValueError("Scan exceeds review page limit")
        subprocess.run(["pdftoppm", "-scale-to", "1800", "-png", str(source), str(Path(tmp) / "page")],
                       capture_output=True, check=True, timeout=25)
        images = sorted(Path(tmp).glob("page-*.png"))
        if len(images) != pages:
            raise ValueError("Incomplete scan rendering")
        texts = [subprocess.run(["tesseract", str(image), "stdout"], capture_output=True,
                                text=True, check=True, timeout=20).stdout.strip() for image in images]
        if any(len(text) < 30 for text in texts) or sum(map(len, texts)) < 100:
            raise ValueError("Unreadable scan")
        return "\n".join(texts)


def pinebluff_agendas(page, known, fetch, read=pinebluff_header):
    """Ignore CDN version changes. Never infer a meeting date from a previous month's minutes."""
    import hashlib
    prefix = "https://img1.wsimg.com/blobby/go/6b36e31f-9195-45ee-b869-44ca81650be6/downloads/"
    out, seen, errors = [], set(), 0
    for href in HREF_RE.findall(page):
        url = urllib.parse.urljoin("https://townofpinebluffnc.org/", html.unescape(href))
        path = url.split("?")[0]
        if not path.startswith(prefix) or path in seen or not re.fullmatch(r"[a-f0-9-]{36}/[^/]+\.pdf",path[len(prefix):],re.I):
            continue
        seen.add(path)
        key = "pinebluff-" + hashlib.sha256(path.encode()).hexdigest()[:20]
        if key in known:
            out.append(dict(known[key], url=url))
            continue
        try:
            header = read(fetch(url))
            work = re.match(
                r"TOWN OF PINEBLUFF WORK SESSION (?:1[0-2]|0?[1-9]):[0-5]\d [AP]\.?M\.? "
                r"(JANUARY|FEBRUARY|MARCH|APRIL|MAY|JUNE|JULY|AUGUST|SEPTEMBER|OCTOBER|NOVEMBER|DECEMBER) "
                r"(\d{1,2}), (20\d\d) AGENDA\b",
                " ".join(header.upper().split())[:240])
            if work:
                day = date(int(work[3]), MONTHS[work[1][:3].lower()], int(work[2])).isoformat()
                out.append(dict(id=key, board="Town of Pinebluff", title="Work session "+day,
                                meeting_date=day, url=url, metadata_only=True, session_kind="work_session"))
                continue
            day = pinebluff_meeting_date(header)
            if not day:
                errors += 1
                continue
            out.append(dict(id=key, board="Board of Commissioners", title="Regular board meeting "+day,
                            meeting_date=day, url=url, metadata_only=True))
        except Exception:
            errors += 1
    return out, errors


def kenly_index(page, base, agendas, today):
    """Keep archived minutes distinct. Only the verified 404 has a replacement link."""
    minutes = {}
    for raw in HREF_RE.findall(page):
        url = urllib.parse.urljoin(base, html.unescape(raw))
        if not url.startswith("https://townofkenly.com/wp-content/uploads/"):
            continue
        name = urllib.parse.unquote(urllib.parse.urlsplit(url).path.split("/")[-1])
        if "minutes" not in name.lower() or "agenda" in name.lower():
            continue
        stamp = name_date(name)
        if stamp and stamp <= today.isoformat():
            minutes[url] = dict(date=stamp,label="Council minutes",url=url)
    broken = "https://townofkenly.com/wp-content/uploads/2023/04/May-8-2023-Agenda-CONDENSED.pdf"
    fallback = "https://townofkenly.com/wp-content/uploads/2023/06/May-08-2023-minutes-1.pdf"
    gaps = []
    if fallback in minutes and any(a["url"] == broken for a in agendas):
        gaps.append(dict(date="2023-05-08", original=broken, minutes=fallback))
        agendas = [a for a in agendas if a["url"] != broken]
    return agendas, list(minutes.values()), gaps
