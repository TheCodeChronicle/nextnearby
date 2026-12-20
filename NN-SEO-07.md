# NN-SEO-07 · Advanced SEO Intelligence

**2026-12-20 · Production release with external follow-up**

Repository TheCodeChronicle/nextnearby on main. No paid resources added. The production property is https://nextnearby.onrender.com/. The private dashboard is https://nextnearby-traffic.onrender.com/dashboard.html.

## Delivered

- f1420c7d deployed the read-only monitor and 180-day Pacific-time Web Search window. The existing OAuth grant and encrypted refresh token were preserved. No additional scope, reconnect, resubmission or indexing request.
- 143329ca deployed owner charts, responsive controls, build audit, address-specific Clayton records, metadata and related-page links. The live robots directive points to the production sitemap. The 05:12 UTC build audit returned 1,901 of 1,901 matching canonicals, 1,729 pages containing structured data, no duplicate title groups and no missing inbound links among sitemap pages.
- 63cea64b added Chromium and WebKit checks, updated the workflow author and included SEO tests in security CI. [Browser run](https://github.com/TheCodeChronicle/nextnearby/actions/runs/50584715899) and [security run](https://github.com/TheCodeChronicle/nextnearby/actions/runs/50584715903) passed. Both engines exercised date controls from 320 to 1280 CSS pixels with synthetic responses. The production login screen was checked without using the private report key.
- All 336 Python tests, publication reconciliation, six Node test cases and owner, traffic, vault and partner regression scripts passed. Separate builds verified distinct Dunkin’ addresses, legacy transfer behavior, sitemap hosts and generated links.
- All 15 workflow definitions were checked and active. The daily archive automation now uses the renamed repository. No remaining old repository string in scheduled prompts. The old path remains in historical notes, compatibility tests, migration routing and build rewriting only. Both GitHub Pages prefixes preserve the saved-list transfer route. No legacy paths remained in built public text.
- The owner script is hash-allowlisted. Unauthenticated private routes are covered by tests. Row-level security and lack of anonymous and ordinary authenticated table reads were checked on the four NextNearby Supabase tables. Search terms, raw API responses and OAuth values are excluded from the monitor snapshot. This is a targeted release review.

## Deployment follow-up

- The legacy routing update c4276b36 passed the private API checks. The automated municipal refresh f7e62077 followed it on main. The fresh production audit at 05:15 UTC on December 20 returned 1,900 matching canonical URLs of 1,900, 1,728 pages with structured data, no audit issues, no duplicate titles and no unlinked sitemap pages. Both Clayton Dunkin’ records remained distinct and the business listing ID set was unchanged.
- The sitemap count at Google’s earlier read can differ from the current file after routine updates. Use the owner dashboard for private, timestamped Search Console observations. The public build report measures technical publishing only.

## Outstanding ledger

| Item | State | Completion evidence |
| --- | --- | --- |
| Google discovery | External, monitoring | Recheck priority pages after Google recrawls. The six-page sample cannot establish sitewide index coverage. Use Search Console URL Inspection for manual requests on priority pages if necessary. |
| Performance availability | External, monitoring | Wait for real date, query or page rows. Distinguish a successful empty result from a request error. No missing dates are filled with zeros. |
| Long-lived authorization | Google Cloud setting unverified | Check the matching OAuth project's Audience and publishing status. External Testing can expire a Search Console refresh token after seven days. Review verification requirements for production publishing. Preserve working access and only authorize again if required. |
| Scheduled checks | Best effort on free hosting | Performance reports cache for an hour. Index diagnostics reuse the latest private snapshot for six hours. Checks run during service startup, while awake and on owner report loads. Sleeping hosts can delay polling. |
| Municipal data refresh | Separate workflow | The existing watch job is independent of the release checks. New publication totals may change with municipal updates. |

## Official references

- [Search Analytics](https://developers.google.com/webmaster-tools/v1/searchanalytics/query)
- [URL Inspection](https://developers.google.com/webmaster-tools/v1/urlInspection.index/inspect)
- [Sitemap listing](https://developers.google.com/webmaster-tools/v1/sitemaps/list)
- [OAuth refresh-token expiration](https://developers.google.com/identity/protocols/oauth2#expiration)
