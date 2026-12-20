# NN-SEO-08 · Search discovery and organic growth

**Deployed on December 20, 2026** · [Production audit](https://nextnearby.onrender.com/seo-health.json) · [Owner dashboard](https://nextnearby-traffic.onrender.com/dashboard.html)

## Delivered

- afc5c5c8 added county and project navigation, related records, structured data and the static crawl graph.
- c9a3f678 expanded the read-only Search Console monitor and added dashboard diagnostics. Both Render services reached live status. The existing encrypted grant was reused.
- The 05:20 UTC production audit found 1,900 matching canonicals and 1,900 pages with structured data. Shortest paths from the homepage were 95 pages one click away, 567 two clicks away and 1,237 three clicks away. Each sitemap URL had at least two distinct inbound sitemap pages. Fragments and repeated links from a single page do not count as separate sources.
- Sample checks cover five priority URLs plus a daily rotating town, county, business, development and municipal project. The monitor keeps one aggregate per UTC day for up to 14 observed days. The first expanded snapshot was verified in private storage. No query text, access tokens or private results are included in public audit files.
- [Browser regression](https://github.com/TheCodeChronicle/nextnearby/actions/runs/50585428367) and [security regression](https://github.com/TheCodeChronicle/nextnearby/actions/runs/50585428445) passed. Local checks passed for 336 Python tests, seven Node cases, publication and existing owner, partner, vault and analytics scripts. Run node build-static.mjs followed by python3 verify_discovery.py on a clean checkout for independent link traversal and JSON parsing.

## Outstanding

| Item | Status and next evidence |
| --- | --- |
| Google crawling | External. Compare future inspections after the next Google crawl. A submitted URL and a working link do not guarantee inclusion. |
| Search data | Watch for actual daily, page and query rows. Keep missing days separate from reported zero values. |
| OAuth longevity | External publishing status remains unverified. Existing authorization is working. |
| Monitoring cadence | Best effort every six hours while the free service runs, also checked on startup and dashboard report requests. A rotating sample cannot measure total indexed share. |

Previous release · [NN-SEO-07](NN-SEO-07.md)
