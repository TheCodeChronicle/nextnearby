"""Published meeting indexes. Separate links to adopted minutes from agenda links."""
from datetime import date
import hashlib
import html
import re
from urllib.parse import urljoin, urlsplit
from pdflist import HREF_RE, name_date


def text(markup):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", markup)).split())


def document(base, href, directory):
    url = urljoin(base, html.unescape(href).replace(" ", "%20"))
    parts = urlsplit(url)
    if (parts.hostname != urlsplit(base).hostname or parts.scheme not in ("http","https")
            or parts.netloc != parts.hostname or not parts.path.startswith(directory)
            or not parts.path.lower().endswith(".pdf")):
        return None
    return parts._replace(scheme="https").geturl()


def agenda(board, day, url):
    key = hashlib.sha256((board+"|"+day).encode()).hexdigest()[:20]
    return dict(id="board-"+key, board=board, meeting_date=day, url=url,
                title=board+" · "+day, metadata_only=True)


def wilsons_mills(page, base, today):
    rows, minutes = {}, {}
    for row in re.findall(r"<tr\b[^>]*>(.*?)</tr>", page, re.I|re.S):
        field = re.search(r"<td\b[^>]*>(.*?)</td>", row, re.I|re.S)
        stamp = re.search(r'<time\b[^>]*datetime="(\d{4}-\d{2}-\d{2})', row)
        if not field or not stamp:
            continue
        title = text(field[1])
        if not re.search("Planning Board|Council",title,re.I) or re.search("cancel",title,re.I):
            continue
        try:
            day = date.fromisoformat(stamp[1])
        except ValueError:
            continue
        board = "Planning Board" if "planning board" in title.lower() else "Town Council"
        if "session" in title.lower() or "special" in title.lower():
            board = title
        for raw in HREF_RE.findall(row):
            link = document(base, raw, "/sites/default/files/uploads/")
            if not link:
                continue
            folder = urlsplit(link).path.split("/")[-2]
            if folder == "minutes" and day <= today:
                minutes[link] = dict(date=day.isoformat(), label=board+" minutes", url=link)
            if folder in ("agendas","other-agenda-files"):
                item = agenda(board, day.isoformat(), link)
                if folder == "other-agenda-files" or item["id"] not in rows:
                    rows[item["id"]] = item
    return list(rows.values()), list(minutes.values())


def dated_links(page, base, slug, today):
    """Micro groups Wix documents by year and type. Pine Level dates its minutes by anchor."""
    rows, minutes = {}, {}
    section = None
    for match in re.finditer(r'<h[1-6]\b[^>]*>(.*?)</h[1-6]>|<a\b[^>]*?href="([^"]+)"[^>]*>(.*?)</a>', page, re.I|re.S):
        heading, raw, label = match.groups()
        if heading is not None:
            links = HREF_RE.findall(heading)
            if not links:
                section = re.fullmatch(r"(20\d\d) (Minutes|Agendas)",text(heading),re.I)
                continue
            raw, label = links[0], heading
        micro = slug == "micro"
        url = document(base, raw, "/_files/ugd/" if micro else "/wp-content/uploads/")
        label = text(label)
        if not url or not re.match(r"^[A-Za-z]+ \d{1,2},? 20\d\d\b",label):
            continue
        day = name_date(label)
        if not day or (micro and (not section or section[1] != day[:4])):
            continue
        board = "Board of Commissioners"
        if re.search(r"special|SCM|work session",label,re.I):
            board += " Special Meeting"
        if micro and section[2].lower() == "agendas":
            item = agenda(board, day, url)
            rows[item["id"]] = item
        elif day <= today.isoformat() and today.year-1 <= int(day[:4]):
            minutes[url] = dict(date=day,label=board+" minutes",url=url)
    return list(rows.values()), list(minutes.values())


def apex_planning(page, base, today):
    """Collect published Apex Planning Board agendas and explicitly dated minutes."""
    rows, minutes = {}, {}
    for raw, markup in re.findall(r"""<a\b[^>]*?href=["']([^"']+)["'][^>]*>(.*?)</a>""", page, re.I|re.S):
        label = text(markup)
        if re.search(r"cancel|schedule",label,re.I):
            continue
        link = urljoin(base, html.unescape(raw))
        u = urlsplit(link)
        if u.scheme != "https" or u.netloc not in ("apexnc.org","www.apexnc.org") or not re.fullmatch(r"/DocumentCenter/View/\d+(?:/[^?#]*)?",u.path,re.I):
            continue
        if re.search(r"\bplanning board agenda\b",label,re.I):
            stamp = re.search(r"([A-Za-z]+ \d{1,2},? 20\d\d)",label)
            day = name_date(stamp[1]) if stamp else None
            if not day:
                slug = re.search(r"(?<!\d)(\d\d)(\d\d)(20\d\d)(?!\d)",u.path.rsplit("/",1)[-1])
                if slug:
                    try:
                        day = date(int(slug[3]),int(slug[1]),int(slug[2])).isoformat()
                    except ValueError:
                        day = None
            if not day or abs((date.fromisoformat(day)-today).days)>180:
                continue
            item = agenda("Planning Board",day,link)
            rows[item["id"]] = item
        else:
            stamp = re.fullmatch(r"(\d{1,2})-(\d{1,2})-(20\d\d)\s*\(PDF\)",label,re.I)
            if not stamp:
                continue
            # A date-only link is eligible only within a published minutes section.
            # Require the document URL to independently identify minutes.
            if not re.search(r"minutes|(?:^|[-_/])mins?(?:[-_/.]|$)",u.path,re.I):
                continue
            try:
                day = date(int(stamp[3]),int(stamp[1]),int(stamp[2]))
            except ValueError:
                continue
            if day > today:
                continue
            minutes[link] = dict(date=day.isoformat(),label="Planning Board minutes",url=link)
    if not rows:
        raise ValueError("No verified Apex planning agenda links")
    return list(rows.values()), list(minutes.values())


def zebulon_agendas(page, base, today):
    """Index dated official agenda PDFs only; do not infer meetings from notices."""
    rows = {}
    for raw in HREF_RE.findall(page):
        link = document(base, raw, "/sites/default/files/uploads/")
        if not link:
            continue
        filename = urlsplit(link).path.rsplit("/",1)[-1]
        if not re.search(r"agenda",filename,re.I) or re.search(r"cancel|minutes",filename,re.I):
            continue
        stamp = re.match(r"(\d{1,2})[.-](\d{1,2})[.-](20\d{2})",filename)
        if not stamp:
            continue
        try:
            day = date(int(stamp[3]),int(stamp[1]),int(stamp[2]))
        except ValueError:
            continue
        if abs((today-day).days)>365:
            continue
        # Do not assign an unnamed packet to a particular board.
        if re.search(r"planning[-_ ]board",filename,re.I):
            board = "Planning Board"
        elif re.search(r"(?:^|[-_])(?:boc|commissioners)(?:[-_.]|$)",filename,re.I):
            board = "Board of Commissioners"
        else:
            board = "Municipal meeting (board unverified)"
        item = agenda(board,day.isoformat(),link)
        rows.setdefault(item["id"],item)
    if not rows:
        raise ValueError("No dated official Zebulon agenda PDFs in index")
    return list(rows.values()), []
