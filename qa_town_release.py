"""Validate the built public site. Run from the repository root after build-static."""
import json
import os
import threading
from functools import partial
from html import unescape
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

profiles = json.loads(Path('town-identity.json').read_text())
guides = json.loads(Path('traffic/partners.json').read_text())['towns']
assert len(profiles['editorialCandidates']) == 18
assert profiles['towns']['fuquay-varina']['editorialTagline'] == 'Two Downtowns, New Possibilities.'
for slug, approved in profiles['editorialCandidates'].items():
    row = profiles['towns'][slug]
    assert [row['editorialTagline'], row['editorialTaglineEs']] == [approved['en'], approved['es']]
for slug in guides:
    row = profiles['towns'][slug]
    page = unescape(Path(f'docs/{slug}/index.html').read_text())
    assert row['editorialTagline'] in page and row['historySource'] in page, slug
    for key in ['nn-town-story', 'town-about', 'town-calendar', 'town-centers']:
        assert f'"{key}"' in page, (slug, key)
assert Path('docs/index.html').read_text().count('data-nn-tagline-notice') == 1

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory='docs'))
threading.Thread(target=server.serve_forever, daemon=True).start()
base = f'http://127.0.0.1:{server.server_port}'
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv('NN_CHROMIUM'))
    for width, lang, theme in [(360, 'es', 'dark'), (1280, 'en', 'light')]:
        p = browser.new_page(viewport={'width': width, 'height': 840})
        p.set_default_timeout(10000)
        p.add_init_script(f"localStorage.setItem('nextnearby-language','{lang}');localStorage.setItem('nextnearby-theme','{theme}')")
        errors = []
        p.on('pageerror', lambda e: errors.append(str(e)))
        for slug in ['fuquay-varina', 'mebane', 'coats']:
            p.goto(f'{base}/{slug}/', wait_until='domcontentloaded')
            suffix = 'Es' if lang == 'es' else ''
            assert p.inner_text('.nn-town-tagline') == profiles['towns'][slug]['editorialTagline'+suffix]
            assert not p.is_visible('.nn-town-tagline-credit')
            p.click('.nn-town-story summary')
            assert profiles['towns'][slug]['history'+suffix] in p.inner_text('.nn-town-story')
            assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
        p.goto(base+'/real-estate/?town=Aberdeen&compare=Apex')
        p.wait_for_selector('#re-counts table')
        p.click('#studio summary')
        p.wait_for_function("Array.from(document.querySelector('#studio-record').options).some(o=>o.text.includes('Nova Vita Coffee'))")
        value = p.locator('#studio-record option').filter(has_text='Nova Vita Coffee').first.get_attribute('value')
        p.select_option('#studio-record', value)
        p.wait_for_selector('#studio-save')
        assert 'Nova Vita Coffee' in p.get_attribute('canvas#studio-image','aria-label')
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'), width
        with p.expect_download() as download:
            p.click('#studio-save')
        data = download.value.path().read_bytes()
        assert data.startswith(b'\x89PNG') and len(data)>10000
        if os.getenv('NN_SAMPLES'):
            download.value.save_as(Path(os.environ['NN_SAMPLES'])/f'aberdeen-{lang}.png')
        p.select_option('#studio-layout','1350')
        p.wait_for_selector('#studio-save')
        assert p.locator('#studio-image').evaluate('c=>c.height') == 1350
        assert not errors, errors
        p.close()
server.shutdown()
print(len(guides), 'guides, approved profiles, stories, comparisons and PNG exports passed')
