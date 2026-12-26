"""Review-only Carthage packet case extraction. Never modifies published data."""
import argparse
import json
import os
import re
import subprocess
import tempfile
from datetime import date
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit, unquote, quote
from urllib.request import Request, build_opener, HTTPRedirectHandler

ROOT = Path(__file__).resolve().parent
HOST = "www.townofcarthage.org"
MAX_PDF = 48 * 1024 * 1024
MAX_TEXT = 4 * 1024 * 1024
CASE = re.compile(r"(?<![A-Za-z0-9])(PUD|RZ|CZ|ANX|UR|SUP|TA|ORD|S)\s*[-.\u2013]\s*(\d{1,2})\s*[-.\u2013]\s*(\d{2})(?:\s*-\s*([A-Z]{2,4})\b)?")
PARCEL = re.compile(r"(?<!\d)\d{8}(?:\d{2,4})?(?!\d)")
PARCEL_LINE = re.compile(r"(?i)\b(?:PAR\s*ID|PARID|PID|Parcel)\b[^\n]*")
MONTHS = "January February March April May June July August September October November December".split()
HEADER = re.compile(r"(" + "|".join(MONTHS) + r")\s+(\d{1,2})(?:st|nd|rd|th)?,\s*(20\d\d)")

def validate_url(url):
    if not isinstance(url, str) or any(ord(c) < 32 or ord(c) == 127 for c in url):
        raise ValueError("invalid municipal URL")
    u = urlsplit(url)
    path = unquote(u.path)
    if (u.scheme != "https" or u.netloc != HOST or u.query or u.fragment
            or not path.startswith("/files/") or not path.lower().endswith(".pdf")
            or ".." in path.split("/") or "\\" in path or "%" in path
            or any(ord(c) < 32 or ord(c) == 127 for c in path)):
        raise ValueError("not an approved Carthage PDF")
    return u._replace(path=quote(path, safe="/")).geturl()

class MunicipalRedirect(HTTPRedirectHandler):
    max_redirections = 3
    max_repeats = 2
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return super().redirect_request(req, fp, code, msg, headers, validate_url(newurl))

def output_path(path, root=ROOT):
    out, root = Path(path).resolve(), Path(root).resolve()
    if out == root or root in out.parents or out.suffix.lower() != ".json":
        raise ValueError("review output must be JSON outside repository")
    return out

def header_date(text):
    found = HEADER.search(text[:600])
    if found:
        try:
            return date(int(found[3]), MONTHS.index(found[1])+1, int(found[2])).isoformat()
        except ValueError:
            pass
    return None

def extract(text, agenda):
    url = validate_url(agenda["url"])
    stated = header_date(text)
    matches = list(CASE.finditer(text))
    rows = {}
    for index, match in enumerate(matches):
        kind, number, year, suffix = match.groups()
        sep = "." if kind in {"ANX", "ORD"} and "." in match.group(0) else "-"
        key = sep.join((kind, f"{int(number):02d}", year)) + (f"-{suffix}" if suffix else "")
        end = matches[index+1].start() if index+1 < len(matches) else len(text)
        window = text[match.start():min(end, match.start()+600)]
        parcels = [p for line in PARCEL_LINE.findall(window) for p in PARCEL.findall(line)]
        row = rows.setdefault(key, {"case":key, "jurisdiction":"Carthage, NC",
            "source_url":url, "listing_date":agenda.get("meeting_date"), "document_date":stated,
            "evidence":" ".join(window.split())[:200], "parcels":[], "status":"needs_review",
            "publish":False, "questions":["Confirm final decision and jurisdiction in adopted minutes."]})
        row["parcels"] = sorted(set(row["parcels"]+parcels))
        note = "Listing date and document date differ." if stated and stated != agenda.get("meeting_date") else ("Document date not verified." if not stated else None)
        if note and note not in row["questions"]:
            row["questions"].append(note)
    return list(rows.values())

def collect(agendas, read_text, previous=()):
    old = {(r["source_url"],r["case"]):dict(r,publish=False) for r in previous}
    rows, errors = dict(old), []
    restricted = False
    for agenda in agendas:
        url = agenda.get("url","")
        try:
            url = validate_url(url)
            if restricted:
                raise ValueError("source skipped after access restriction")
            text = read_text(url)
            if not text or not text.strip():
                raise ValueError("no extractable text; OCR review required")
            found = extract(text,agenda)
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            if isinstance(exc,HTTPError) and exc.code in (401,403,429):
                restricted = True
                exc.close()
            errors.append({"url":url,"error":str(exc)[:300]})
            continue
        for row in found:
            key = (row["source_url"],row["case"])
            prior = old.get(key,{})
            if prior.get("status","needs_review") != "needs_review":
                continue
            if prior:
                row["parcels"] = sorted(set(prior.get("parcels",[])+row["parcels"]))
                row["questions"] = sorted(set(prior.get("questions",[])+row["questions"]))
                row["prior_evidence"] = sorted(set(prior.get("prior_evidence",[])+[prior.get("evidence","")])-{"",row["evidence"]})
            rows[key] = row
    return [rows[k] for k in sorted(rows)],errors

def scan_text(pdf, folder):
    """Bounded OCR fallback for short, image-only municipal documents."""
    info = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True, timeout=10, check=True).stdout
    found = re.search(r"^Pages:\s+(\d+)", info, re.M)
    pages = int(found[1]) if found else 0
    if not 1 <= pages <= 5:
        raise ValueError("Scan requires manual review: page limit exceeded or unknown")
    prefix = Path(folder) / "scan"
    subprocess.run(["pdftoppm", "-f", "1", "-l", str(pages), "-scale-to", "1600", "-png", str(pdf), str(prefix)], timeout=30, check=True, capture_output=True)
    images = sorted(Path(folder).glob("scan-*.png"))
    if len(images) != pages:
        raise ValueError("Incomplete scan rendering")
    texts = [subprocess.run(["tesseract", str(image), "stdout"], timeout=15, check=True, capture_output=True, text=True).stdout.strip() for image in images]
    if any(len(t) < 30 for t in texts):
        raise ValueError("Unreadable scanned page; manual review required")
    return "\n".join(texts)

def read_packet(url):
    url = validate_url(url)
    with tempfile.TemporaryDirectory(prefix="carthage-review-") as tmp:
        pdf, txt = Path(tmp)/"packet.pdf", Path(tmp)/"packet.txt"
        with build_opener(MunicipalRedirect()).open(Request(url,headers={"User-Agent":"NextNearby municipal research"}),timeout=12) as response:
            validate_url(response.geturl())
            payload = response.read(MAX_PDF+1)
        if len(payload)>MAX_PDF or not payload.startswith(b"%PDF-"):
            raise ValueError("invalid or oversized PDF")
        pdf.write_bytes(payload)
        subprocess.run(["pdftotext","-f","1","-l","100","-layout",str(pdf),str(txt)],check=True,timeout=45,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        if txt.stat().st_size>MAX_TEXT:
            raise ValueError("extracted text exceeds limit")
        text = txt.read_text(encoding="utf-8",errors="replace")
        return text if len(text.strip()) >= 100 else scan_text(pdf, tmp)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--state",default=str(ROOT/"data/carthage/state.json"))
    p.add_argument("--out",required=True)
    args = p.parse_args()
    out = output_path(args.out)
    agendas = json.loads(Path(args.state).read_text(encoding="utf-8"))["agendas"].values()
    previous = json.loads(out.read_text(encoding="utf-8"))["rows"] if out.exists() else []
    rows,errors = collect(agendas,read_packet,previous)
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",dir=out.parent,delete=False) as temp:
        temp_path=Path(temp.name)
        json.dump({"publication_allowed":False,"rows":rows,"errors":errors},temp,indent=2)
    try:
        os.replace(temp_path,out)
    finally:
        temp_path.unlink(missing_ok=True)
    print(f"{len(rows)} leads, {len(errors)} source errors")

if __name__ == "__main__":
    main()
