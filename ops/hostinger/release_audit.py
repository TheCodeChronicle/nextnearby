"""Compare a clean public build against a saved production sitemap before promotion."""
import argparse
import json
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

ORIGIN = "https://explorenextnearby.com"


class Metadata(HTMLParser):
    def __init__(self):
        super().__init__()
        self.canonicals = []
        self.pairs = {}
        self.description = ""
        self.social = ""

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "link" and a.get("rel") == "canonical":
            self.canonicals.append(a.get("href"))
        if tag == "link" and a.get("hreflang"):
            self.pairs[a["hreflang"]] = a.get("href")
        if tag == "meta" and a.get("name") == "description":
            self.description = a.get("content", "").strip()
        if tag == "meta" and a.get("property") == "og:url":
            self.social = a.get("content")


def inventory(path):
    rows = [el.text for el in ET.parse(path).iterfind("./{*}url/{*}loc")]
    if not rows or len(rows) != len(set(rows)):
        raise ValueError("Empty or duplicate sitemap entries")
    return set(rows)


def check(root, baseline):
    old = inventory(baseline)
    new = inventory(root / "sitemap.xml")
    errors = defaultdict(list)
    notes = defaultdict(list)
    descriptions = defaultdict(list)
    languages = {}
    for url in sorted(old-new):
        errors["removed"].append(url)
    for url in sorted(new):
        path = urlsplit(url).path
        if not url.startswith(ORIGIN+"/") or not path.endswith("/") or ".." in path.split("/") or url != ORIGIN+path:
            errors["unexpected_url"].append(url)
            continue
        file = root / path.strip("/") / "index.html"
        if not file.is_file():
            errors["missing"].append(url)
            continue
        meta = Metadata()
        meta.feed(file.read_text(encoding="utf-8").partition("</head>")[0])
        if meta.canonicals != [url]:
            errors["canonical"].append(url)
        if meta.social != url:
            notes["sharing_url"].append(url)
        if meta.description:
            descriptions[meta.description].append(url)
        else:
            notes["missing_description"].append(url)
        languages[url] = meta.pairs
    for url, links in languages.items():
        for code, target in links.items():
            if code != "x-default" and (not target or url not in languages.get(target,{}).values()):
                errors["language_return"].append(url)
    notes["duplicate_descriptions"] = [v for v in descriptions.values() if len(v)>1]
    return dict(production=len(old), candidate=len(new), retained=len(old&new),
                paired=sum(bool(v) for v in languages.values()), errors=errors, review=notes)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("baseline",type=Path)
    args=parser.parse_args()
    report=check(args.root,args.baseline)
    print(json.dumps(report,indent=2))
    raise SystemExit(bool(report["errors"]))
