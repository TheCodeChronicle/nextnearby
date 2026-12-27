"""Run against a built copy of docs served over HTTP."""
import sys
from playwright.sync_api import sync_playwright

base = sys.argv[1].rstrip('/')
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    for width, theme in [(320,'light'), (390,'dark'), (1440,'light'), (1280,'dark')]:
        page = browser.new_page(viewport=dict(width=width,height=860),locale='es-MX')
        page.set_default_timeout(5000)
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.add_init_script(f"localStorage.setItem('nextnearby-theme','{theme}')")
        def check(lang):
            page.wait_for_function("lang => document.documentElement.lang===lang && document.documentElement.dataset.nnAppearance && document.querySelector('.nn-languages')",arg=lang)
            assert page.locator('html').get_attribute('lang') == lang
            assert page.locator('html').get_attribute('data-nn-appearance') == theme
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (page.url,width,lang)
            assert not errors, errors
        def switch(lang):
            page.locator(f'.nn-languages button[lang="{lang}"]').click()
            check(lang)
        page.goto(base+'/')
        check('en')
        switch('es')
        assert 'Descubre' in page.locator('h1').first.inner_text()
        page.goto(base+'/search/?q=restaurantes&category=business')
        page.wait_for_selector('[data-project]')
        check('es')
        ids = page.locator('[data-project]').evaluate_all('els=>els.map(e=>e.dataset.project)')
        switch('en')
        assert page.locator('#project-query').input_value() == 'restaurantes'
        assert page.locator('#category').input_value() == 'business'
        assert ids == page.locator('[data-project]').evaluate_all('els=>els.map(e=>e.dataset.project)')
        switch('es')
        page.locator('#watches').evaluate('(el)=>el.open=true')
        page.locator('#save-watch').click()
        page.wait_for_function("document.querySelector('#watch-note').textContent.includes('guardada')")
        switch('en')
        assert 'Search saved' in page.locator('#watch-note').inner_text()
        page.goto(base+'/advertise/')
        page.locator('#company').fill('Example & Co')
        page.locator('#site').fill('https://example.org/path?private=1')
        page.locator('#inquiry button').click()
        switch('es')
        message = page.locator('#message').input_value()
        assert 'Negocio: Example & Co' in message and 'private' not in message, message
        assert 'Patrocinio' in page.locator('#send').get_attribute('href')
        switch('en')
        assert 'Business: Example & Co' in page.locator('#message').input_value()
        page.goto(base+'/project-index/apex/?a=1#test')
        switch('es')
        assert page.url.endswith('/es/project-index/apex/?a=1#test')
        switch('en')
        page.goto(base+'/counties/wilson/')
        page.locator('#query').fill('Kenly')
        switch('es')
        page.wait_for_load_state('domcontentloaded')
        assert page.url.endswith('/es/counties/wilson/')
        assert page.locator('#query').input_value() == 'Kenly'
        assert page.locator('[data-search]:visible').count() == 1
        assert page.locator('h1').inner_text() == 'Condado de Wilson'
        switch('en')
        assert page.locator('#query').input_value() == 'Kenly'
        page.goto(base+'/counties/')
        page.locator('#query').fill('Wake')
        page.locator('#county-coverage').select_option('active')
        switch('es')
        assert page.locator('#county-coverage').input_value() == 'active'
        assert page.locator('#query').input_value() == 'Wake'
        page.goto(base+'/privacy/')
        check('es')
        assert page.locator('#off').inner_text() == 'Desactivar todo análisis'
        switch('en')
        assert page.locator('#off').inner_text() == 'Turn all analytics off'
        for path in ['es/terms','es/faq','es/contact','es/businesses/biscuit-belly-wake-forest']:
            page.goto(base+'/'+path+'/')
            check('es')
        print(width,theme,len(ids),'passed',flush=True)
        page.close()
    browser.close()
