# NN-SEO-09 · Local search growth

December 20, 2026 · [Town comparison](https://nextnearby.onrender.com/local/) · [Live audit](https://nextnearby.onrender.com/seo-health.json) · [Owner dashboard](https://nextnearby-traffic.onrender.com/dashboard.html)

## Release record

- 70d98794 deployed the comparison page, local metadata, linked town highlights, and coverage cards. The live audit showed 61 guides with highlights, 1,901 matching canonicals, 1,901 structured pages, no duplicate titles and a maximum homepage distance of three links. Counts change with municipal updates.
- The public comparison page uses the existing project search data and business records. It includes 61 dedicated municipal guides. County directories remain available separately. Business and project counts can overlap. Record dates reflect tracker events, without implying new construction or a recent business opening.
- Town search runs in the browser. The initial HTML links to all guides without JavaScript. Sort order measures recorded coverage only. Existing public routes, permissions, billing settings and Google scopes are unchanged.
- This release adds the local comparison URL to a full inspection sample. Six priority URLs and five rotating URLs are inspected when the public pool is available. A fallback sample is smaller. Up to 14 observed UTC days of aggregate sample history remain private.

## Verification

336 Python tests, seven Node cases, publication verification, owner and traffic checks passed locally. [Browser CI](https://github.com/TheCodeChronicle/nextnearby/actions/runs/50586101751) passed in Chromium and WebKit. [Security and public build checks](https://github.com/TheCodeChronicle/nextnearby/actions/runs/50586101713) passed. Production spot checks covered search, ranking, Clayton highlights and a source-linked record.

## Outstanding

- Google controls crawl timing, canonical selection and indexing. Follow the comparison URL in the private inspection panel. Changes in sample size are not growth metrics.
- Wait for actual query and page data before attributing traffic to this release. No estimates substitute for missing rows.
- Existing free-tier sleep and external OAuth publishing caveats from [NN-SEO-08](NN-SEO-08.md) remain.
