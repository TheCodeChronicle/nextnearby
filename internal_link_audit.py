"""Audit generated internal navigation without fetching external websites."""
import argparse
from collections import Counter
from html.parser import HTMLParser
import json
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote

HOST="https://nextnearby.onrender.com"

class Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.hrefs=[]
    def handle_starttag(self, tag, attrs):
        if tag=="a":
            href=dict(attrs).get("href")
            if href: self.hrefs.append(href)
    handle_startendtag=handle_starttag

def audit(root):
    root=Path(root).resolve()
    files={p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
    pages=sorted(p for p in files if p.endswith(".html"))
    broken=Counter()
    checked=0
    for page in pages:
        parser=Links()
        parser.feed((root/page).read_text(encoding="utf-8",errors="replace"))
        url=HOST+"/"+(page[:-10] if page.endswith("index.html") else page)
        for href in parser.hrefs:
            if not href.strip() or href.startswith("#"): continue
            try:
                target=urlsplit(urljoin(url,href))
                if target.scheme not in ("http","https") or target.netloc!=urlsplit(HOST).netloc:
                    continue
                path=unquote(target.path).lstrip("/")
            except ValueError:
                continue
            checked+=1
            # Queries and fragments do not change the static file destination.
            candidates=[path] if path else []
            candidates.append(path.rstrip("/")+"/index.html" if path else "index.html")
            if not any(p in files for p in candidates):
                broken[(page,target.path)]+=1
    return {"pages":len(pages),"internal_links_checked":checked,
            "broken_pairs":len(broken),"broken_occurrences":sum(broken.values()),
            "broken":[{"page":p,"target":t,"count":n} for (p,t),n in sorted(broken.items())]}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--root",default="docs")
    p.add_argument("--output",required=True)
    p.add_argument("--strict",action="store_true")
    args=p.parse_args()
    report=audit(args.root)
    Path(args.output).write_text(json.dumps(report,indent=2))
    print(json.dumps({k:v for k,v in report.items() if k!="broken"}))
    return int(not report["pages"] or (args.strict and report["broken_pairs"]>0))

if __name__=="__main__":
    raise SystemExit(main())
