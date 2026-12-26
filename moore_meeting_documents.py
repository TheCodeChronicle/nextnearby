"""Conservative offline discovery of dated Moore County meeting PDF references."""
import re
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit, unquote, parse_qs
from pdflist import name_date

HOSTS = {"whispering-pines":"www.vwpnc.org","vass":"www.townofvassnc.gov","foxfire":"www.foxfirenc.gov"}
class Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []
        self.href = None
        self.parts = []
    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.href = dict(attrs).get("href")
            self.parts = []
    def handle_data(self, data):
        if self.href:
            self.parts.append(data)
    def handle_endtag(self, tag):
        if tag == "a" and self.href:
            self.links.append((self.href, " ".join("".join(self.parts).split())))
            self.href = None

def discover(html, town, index_url):
    host = HOSTS[town]
    origin = urlsplit(index_url)
    if origin.scheme != "https" or origin.netloc != host:
        raise ValueError("Unexpected municipal source")
    parser = Links()
    parser.feed(html)
    rows = {}
    for href, label in parser.links:
        url = urljoin(index_url, href)
        p = urlsplit(url)
        if p.scheme != "https" or p.netloc != host or p.fragment:
            continue
        filename = unquote(p.path).rsplit("/",1)[-1]
        endpoint = re.fullmatch(r"/apps/boards/meetings/viewdoc/(agenda|minutes|packet)\.ashx", p.path, re.I)
        if endpoint:
            args = parse_qs(p.query, keep_blank_values=True)
            if set(args) != {"meetingid"} or len(args["meetingid"]) != 1 or not re.fullmatch(r"[1-9]\d{0,9}", args["meetingid"][0]):
                continue
            kind = endpoint[1].lower()
            if not re.match(r"^(?:download\s+)?"+kind+r"\s*\(PDF\)", label, re.I):
                continue
        elif p.query or not filename.lower().endswith(".pdf"):
            continue
        if town == "whispering-pines":
            match = re.fullmatch(r"(PlanningandZoningBoard|VillageCouncil)(Agenda|Minutes|Packet)(\d{2})-(\d{2})-(\d{2})\d+[AP]M\d+\.pdf", filename, re.I)
            if match and not p.query:
                from datetime import date
                try:
                    day = date(2000+int(match[5]),int(match[3]),int(match[4])).isoformat()
                except ValueError:
                    continue
                label_day = name_date(label)
                if label_day and label_day != day:
                    continue
                board = "Planning and Zoning Board" if match[1].lower().startswith("planning") else "Village Council"
                rows[url] = {"town":town,"url":url,"meeting_date":day,"document_type":match[2].lower(),"board":board,"title":label or filename,"review_required":True,"publication_allowed":False}
                continue
        evidence = label+" "+filename
        if re.search(r"\b(cancelled|canceled)\b", evidence, re.I):
            continue
        types = set(re.findall(r"\b(agenda|minutes)\b", evidence.replace("_"," ").replace("-"," "), re.I))
        types = {v.lower() for v in types}
        if endpoint:
            types = {kind}
        if len(types) != 1:
            continue
        dates = {d for d in (name_date(label),name_date(filename)) if d}
        if len(dates) != 1:
            continue
        boards = [b for b in ("Town Council","Village Council","Planning Board","Board of Adjustment") if re.search(re.escape(b), evidence.replace("_"," ").replace("-"," "), re.I)]
        rows[url] = {"town":town,"url":url,"meeting_date":dates.pop(),"document_type":types.pop(),
                     "board":boards[0] if len(boards)==1 else None,"title":label or filename,
                     "review_required":True,"publication_allowed":False}
    return sorted(rows.values(),key=lambda x:(x["meeting_date"],x["url"]),reverse=True)
