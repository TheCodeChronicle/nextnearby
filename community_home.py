"""Homepage markup shared by daily publishing and cached rebuilds."""
from html import escape

def upgrade_home(markup, synced):
    import re
    start = markup.index('<a id="home-updates"')
    end = markup.index('</main><footer>', start)
    old = markup[start:end]
    preview = re.search(r'<section class="business-preview">.*?</section>', old, re.S)
    fallback = preview.group(0) if preview else ''
    categories = re.search(r'<section class="business-discovery">.*?</section>', old, re.S)
    directory_start = old.index('<label class="sr" for="town-search">')
    directory_end = old.index('<section class="more-sources">', directory_start)
    directory = old[directory_start:directory_end].removesuffix('</section>\n')
    compact_navigation = '<details class="nn-home-directory"><summary>Browse towns and categories</summary>' + (categories.group(0) if categories else '') + '<p>Directory-only towns have no dedicated project page yet.</p>' + directory + '</details>'
    sections = '''
<section id="my-towns"><div class="section-head"><h2>My Towns radar</h2><a href="saved/#followed-towns">Manage towns</a></div><button type="button" data-nn-gps>Coming Around Me</button><div id="nn-starters" class="nn-home-chips"></div><div id="followed-home" class="business-tiles"></div><p id="follow-feedback" role="status"></p><div id="nn-town-feed"></div><a id="home-updates" href="saved/#update-inbox" hidden><strong id="home-update-count"></strong><span>Review updates &rsaquo;</span></a></section>
<section id="nn-highlights"><div class="section-head"><h2>Highlighted openings &amp; filings</h2><a href="search/">All projects</a></div><div class="nn-home-actions" id="nn-stages"><button data-stage="all" aria-pressed="true">All</button><button data-stage="coming soon" aria-pressed="false">Coming soon</button><button data-stage="approved" aria-pressed="false">Approved</button><button data-stage="under review" aria-pressed="false">Under review</button></div><div class="nn-home-actions"><button id="nn-skeleton" aria-pressed="false">Loading skeleton</button><button id="nn-default" aria-pressed="true">Default</button></div><p id="nn-list-status" role="status"></p><div id="nn-list" class="nn-home-grid"></div><div id="nn-fallback">''' + fallback + '''</div></section>
<section id="nn-explore"><div class="section-head"><h2>Explore nearby</h2><a href="map/">Open full map</a></div><p>Preview of reported project locations.</p><div class="nn-home-map" id="nn-map"></div><h3>Upcoming meetings &amp; rezonings</h3><div id="nn-meetings"></div><a href="updates/">Latest updates</a></section>
<section><h2>Shopping Center Tenant Tracker</h2><div id="nn-centers" class="nn-home-grid"></div></section>
<section><h2>Roadwork &amp; Traffic Impact</h2><div id="nn-roads" class="nn-home-grid"></div></section>
<section><h2>Civic, Park &amp; School Projects</h2><div id="nn-civic" class="nn-home-grid"></div></section>
<section id="areas"><div class="section-head"><h2>North Carolina coverage</h2><a href="regions/">All regions</a></div><div class="nn-home-regions"><a class="nn-home-card" href="regions/nc-triangle/">Triangle</a><a class="nn-home-card" href="regions/nc-fayetteville/">Fayetteville / Sandhills</a><a class="nn-home-card" href="regions/nc-mebane/">Mebane / Alamance</a><a class="nn-home-card" href="regions/">Other NC regions</a></div><a href="counties/">All 100 counties</a><details><summary>More county records</summary><p>Research leads by county. Verification is pending.</p><div class="nn-home-chips"><a href="county-leads/harnett/">Harnett permits</a><a href="county-leads/harnett-projects/">Harnett planning</a><a href="county-leads/orange/">Orange County</a><a href="county-leads/durham-region/">Durham region</a><a href="county-leads/johnston/">Johnston County</a><a href="/county-leads/wilson/">Wilson County</a><a href="/county-leads/wayne/">Wayne County</a></div></details></section>
'''
    sections = sections.replace('</details></section>\n', '</details>' + compact_navigation + '</section>\n', 1)
    markup = markup[:start] + sections + markup[end:]
    markup = markup.replace('<link rel="stylesheet" href="premium.css">','<link rel="stylesheet" href="premium.css"><link rel="stylesheet" href="community-home.css">',1)
    markup = markup.replace('<header class="premium-header">','<header class="premium-header nn-home-header">',1).replace('<a class="nn-header-advertise" href="advertise/">Advertise</a>', '<nav class="nn-home-nav" aria-label="Primary navigation"><a href="#nn-explore">Explore</a><a href="business-verification/">Businesses</a><a href="search/">Developments</a><a href="regions/">Regions</a><a id="nn-home-town-count" href="#my-towns">My Towns (0)</a><a href="submit-lead/">Submit Lead</a></nav>',1)
    markup = markup.replace('<main>','<main class="nn-home">',1)
    markup = markup.replace('</form></section>', '''</form><div class="nn-home-actions"><label for="nn-town-filter">Town</label><select id="nn-town-filter"><option value="">All towns</option></select><button data-nn-gps>Coming Around Me</button></div><div class="nn-home-actions" id="nn-intent"><button data-intent="all" aria-pressed="true">All</button><button data-intent="business" aria-pressed="false">Businesses</button><button data-intent="homes" aria-pressed="false">Housing</button><button data-intent="other" aria-pressed="false">Other</button></div><div class="nn-home-actions" aria-label="Detail level"><button id="nn-overview" aria-pressed="true">Overview</button><button id="nn-technical" aria-pressed="false">Technical</button></div><div id="nn-gps-status" role="status" hidden><span></span><button id="nn-clear-gps">Clear GPS</button></div></section>''',1)
    footer = '<footer><div class="nn-home-footer"><div><h3>Explore</h3><a href="search/">Developments</a><a href="map/">Map</a><a href="regions/">Regions</a></div><div><h3>Community</h3><a href="submit-lead/">Submit Lead</a><a href="advertise/">Advertise</a><button id="nn-footer-badge" type="button">Verified Opening Badge</button></div><div><h3>Trust</h3><a href="source-health/">Source coverage</a><a href="research-leads/">Research snapshots</a><a href="saved/">Saved</a></div></div><p class="muted" id="nn-freshness" data-synced="'+escape(str(synced),quote=True)+'">NC records synced '+escape(str(synced))+'</p><p>Public records may be incomplete; verify with the relevant authority.</p></footer>'
    markup = re.sub(r'<footer>.*?</footer>',lambda _:footer,markup,count=1,flags=re.S)
    return markup.replace('</body>','<script src="community-home.js" defer></script></body>',1)
