"""Release checks for the generated site, independent of Render."""
import gzip
import json
from pathlib import Path
import unittest


class ReleaseChecks(unittest.TestCase):
    def test_skip_only_background_reports(self):
        for name in ('performance-baseline','probe','research-source-monitor'):
            self.assertIn('git commit -m "[skip render]', Path(f'.github/workflows/{name}.yml').read_text())
        self.assertNotIn('[skip render]',Path('.github/workflows/watch.yml').read_text())

    @unittest.skipUnless(Path('docs/home-feed.bin').exists(),'requires static build')
    def test_compressed_feeds_match_sources(self):
        root=Path('docs')
        def raw(key):
            return json.loads((root/(key+'.json')).read_bytes())
        def packed(key):
            return json.loads(gzip.decompress((root/(key+'.bin')).read_bytes()))
        feed=packed('home-feed')
        self.assertEqual(feed[0],raw('search/tracking'))
        self.assertEqual(feed[1],raw('business-verification/registry'))
        self.assertEqual(feed[2]['places'],raw('map/projects')['places'])
        self.assertEqual(feed[2]['records'],[{k:r[k] for k in ('id','coordinates') if k in r} for r in raw('map/projects')['records']])
        self.assertEqual(feed[3:],list(map(raw,['transportation-data','community-replacements','community-record-links'])))
        self.assertEqual(packed('search/projects'),raw('search/projects'))
        for key in ('home-feed','search/projects'):
            self.assertLess((root/(key+'.bin')).stat().st_size,(root/'search/projects.json').stat().st_size)

    def test_approved_locations_remain_distinct(self):
        rows=json.loads(Path('docs/search/projects.json').read_text())
        locations={r['name']:r['id'] for r in rows if r['town']=='Fuquay-Varina' and r['name'] in ('Chase Bank','Chase Bank - Gold Leaf')}
        self.assertEqual(len(set(locations.values())),2)
