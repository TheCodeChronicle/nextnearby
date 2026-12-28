"""Exercise map layout in WebKit with an iPhone-sized touch viewport."""
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from functools import partial
import threading
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parent / "docs"
server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(root)))
threading.Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}/map/"
try:
    with sync_playwright() as p:
        browser = p.webkit.launch()
        for width in (320, 390, 430):
            context = browser.new_context(viewport={"width": width, "height": 844}, is_mobile=True, has_touch=True, device_scale_factor=3)
            page = context.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            # Keep layout checks independent of the external tile service.
            page.route("https://tile.openstreetmap.org/**", lambda route: route.fulfill(
                content_type="image/svg+xml", body='<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256"><rect width="256" height="256" fill="#cde"/></svg>'))
            page.goto(url)
            pane = page.locator("#development-map .leaflet-tile-pane")
            pane.locator("img.leaflet-tile").first.wait_for(timeout=25000)
            assert pane.evaluate("e => getComputedStyle(e).position === 'absolute'")
            assert page.locator("#development-map").evaluate("e => getComputedStyle(e).overflow === 'hidden'")
            assert page.evaluate("document.documentElement.scrollWidth") <= width
            assert not page.locator("#map-extra-filters").evaluate("e=>e.open")
            assert not page.locator("#map-transport-disclosure").evaluate("e=>e.open")
            page.locator("#map-extra-filters summary").click()
            assert page.locator("#map-saved").is_visible()
            page.locator("#map-extra-filters summary").click()
            assert page.locator("#map-search-link").is_visible()
            page.locator("#map-town").select_option(label="Cary")
            page.locator("#map-fit").click()
            page.locator("#map-list button").first.click()
            page.locator("#development-map .leaflet-popup").wait_for()
            assert not errors, errors
            page.route("**/vendor/leaflet-*/leaflet.js", lambda route: route.abort())
            page.reload()
            page.locator("#map-list button").first.wait_for()
            assert page.locator("#development-map").is_hidden()
            assert "Map unavailable" in page.locator("#map-count").inner_text()
            context.close()
            print(f"WebKit map checks passed at {width}px")
        browser.close()
finally:
    server.shutdown()
