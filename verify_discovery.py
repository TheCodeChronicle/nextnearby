"""Validate the published crawl graph from links, independent of the Node generator."""
from collections import Counter, defaultdict, deque
from pathlib import Path
import json
from html import unescape
import re
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree
import sys

def verify(root):
    audit = json.loads((root / "seo-health.json").read_text())
    site = audit["host"] + "/"
    urls = [n.text for n in ElementTree.parse(root / "sitemap.xml").findall(".//{*}loc")]
    pages = set(urls)
    assert len(pages) == len(urls) == audit["total"] == audit["canonicalCount"]
    assert not audit["issues"] and not audit["duplicateTitles"]
    inbound = defaultdict(set)
    edges = defaultdict(set)
    for url in pages:
        assert url.startswith(site) and url.endswith("/")
        html = (root / urlsplit(url).path.lstrip("/") / "index.html").read_text()
        blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
        assert blocks, url
        for block in blocks:
            json.loads(block)
        for href in re.findall(r"""<a\b[^>]*?\bhref=["']([^"']+)""",html,re.I):
            dest = urlsplit(urljoin(url,href))
            target = dest._replace(query="",fragment="").geturl().removesuffix("index.html")
            if target in pages and target != url:
                edges[url].add(target)
                inbound[target].add(url)
    queue = deque([site])
    depth = {site:0}
    while queue:
        here = queue.popleft()
        for dest in edges[here]:
            if dest not in depth:
                depth[dest] = depth[here]+1
                queue.append(dest)
    assert set(depth) == pages
    assert max(depth.values()) <= 3
    assert dict(Counter(map(str, depth.values()))) == audit["discovery"]["depth"]
    single = sorted(urlsplit(p).path for p in pages if p != site and len(inbound[p]) == 1)
    assert single == sorted(audit["discovery"]["singleSource"])
    pools = json.loads((root / "discovery-sample.json").read_text())
    for kind, pool in pools.items():
        assert pool and all(site + p + "/" in pages for p in pool), kind
    directory = (root/'local/index.html').read_text()
    guides = re.findall(r'data-guide="([a-z-]+)"', directory)
    assert len(guides) == len(set(guides)) and set(guides) == set(pools['town'])
    titles, summaries = set(), set()
    for slug in guides:
        html = (root / slug / 'index.html').read_text()
        title = re.search(r'<title>(.*?)</title>', html).group(1)
        description = re.search(r'<meta name="description" content="([^"]+)"',html).group(1)
        assert title not in titles and description not in summaries, slug
        titles.add(title)
        summaries.add(description)
        section = re.search(r'<section class="nn-local".*?</section>',html,re.S).group()
        for link in re.findall(r'href="(/[^"]*)"',section):
            target = urlsplit(urljoin(site,unescape(link)))._replace(query='',fragment='').geturl()
            assert target in pages, (slug,link)
    print(len(pages), "reachable pages,", len(single), "single-source pages,", max(depth.values()), "clicks maximum")

if __name__ == "__main__":
    verify(Path(sys.argv[1] if len(sys.argv)>1 else "docs"))
