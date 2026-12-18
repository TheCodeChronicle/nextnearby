"""Build the public sitemap from published directories, excluding personal views."""
import json
import re
from pathlib import Path
from xml.etree import ElementTree as ET

BASE = "https://thecodechronicle.github.io/wake-watch/"
ROOT = Path(__file__).resolve().parent


def generate(root=ROOT):
    docs = root / "docs"
    paths = {"", "map", "search", "updates", "regions", "business-verification"}
    paths.add("counties")
    paths.update(p.parent.relative_to(docs).as_posix() for p in (docs/"counties").glob("*/index.html"))
    for file in (root/"towns").glob("*.json"):
        slug = json.loads(file.read_text(encoding="utf-8"))["slug"]
        if not re.fullmatch("[a-z0-9-]+", slug) or slug in {"saved","admin","command"}:
            raise ValueError("Invalid public town path")
        paths.add(slug)
    catalog = json.loads((root/"regions.json").read_text(encoding="utf-8"))
    for region in catalog["regions"]:
        if region["status"]=="active" and re.fullmatch("nc-[a-z0-9-]+",region["id"]):
            paths.add("regions/"+region["id"])
    tree = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    for path in sorted(paths):
        if (docs/path/"index.html").is_file():
            entry = ET.SubElement(tree,"url")
            ET.SubElement(entry,"loc").text = BASE + (path+"/" if path else "")
    if not len(tree):
        raise ValueError("No public pages")
    ET.indent(tree)
    ET.ElementTree(tree).write(docs/"sitemap.xml", encoding="utf-8", xml_declaration=True)
    print("Public sitemap URLs:",len(tree))


if __name__=="__main__":
    generate()
