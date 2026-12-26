"""Exercise local discovery without submitting any public analytics."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path('docs').resolve()
def route(request):
    from urllib.parse import urlsplit
    url = urlsplit(request.request.url)
    path = (root / url.path.lstrip('/')).resolve()
    if url.netloc != 'local.test' or root not in path.parents:
        return request.abort()
    if path.is_dir():
        path = path / 'index.html'
    if not path.is_file():
        return request.abort()
    request.fulfill(path=path)

with sync_playwright() as pw:
    browser = getattr(pw,sys.argv[1]).launch()
    page = browser.new_page(viewport={'width':320, 'height':720})
    page.route('**/*',route)
    page.goto('https://local.test/local/')
    page.fill('#guide-find','fuquay varina')
    assert page.locator('#guide-results article').count()==1
    page.fill('#guide-find','')
    page.select_option('#guide-sort','projects')
    values = page.locator('#guide-results article').evaluate_all('(cards)=>cards.map(x=>Number(x.dataset.projects))')
    assert values and values==sorted(values, reverse=True)
    page.fill('#guide-find','Clayton')
    page.locator('#guide-results h3 a').click()
    highlights = page.locator('.nn-local[aria-labelledby="local-highlights"]')
    highlights.wait_for()
    for width in (320,375,430,760):
        page.set_viewport_size({'width':width,'height':740})
        assert page.locator('.nn-local').evaluate_all('(sections)=> sections.length>0 && sections.every(e=>e.scrollWidth<=e.clientWidth+1 && e.getBoundingClientRect().right<=innerWidth+1)')
    assert highlights.locator('li a').count()>0
    browser.close()
    print('PASS local town search, sort, linked records and responsive highlights')
