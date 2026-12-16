import json
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as ET
from publish_seo import BASE,generate
from render import render_index


class Sitemap(unittest.TestCase):
    def test_published(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"towns").mkdir()
            for slug in ("town","missing"):
                (root/"towns"/(slug+".json")).write_text(json.dumps({"slug":slug}))
            for path in ("","town","saved","regions/nc-test"):
                folder=root/"docs"/path
                folder.mkdir(parents=True,exist_ok=True)
                (folder/"index.html").touch()
            (root/"regions.json").write_text('{"regions":[{"id":"nc-test","status":"planned"}]}')
            generate(root)
            urls=[el.text for el in ET.parse(root/"docs/sitemap.xml").findall(".//{*}loc")]
            self.assertEqual(urls,[BASE,BASE+"town/"])
            (root/"towns/bad.json").write_text('{"slug":"../private"}')
            with self.assertRaises(ValueError):generate(root)

    def test_home(self):
        html=render_index([],date(2026,12,16))
        meta=json.loads(html.split('type="application/ld+json">')[1].split('</script>')[0])
        self.assertEqual(meta["url"],BASE)
        self.assertIn('rel="canonical" href="'+BASE+'"',html)
