# NextNearby release register · December 29, 2026 ET

Draft [PR 90](https://github.com/TheCodeChronicle/nextnearby/pull/90) stacks on #89 at d6040c06. Main through 39c78655 was merged in ecb4fc17. Review the separate #87 storage and scheduler changes before promotion. #83 work was carried through #85. No production deployment, database write, service retirement, payment or subscriber delivery in this pass.

## Acceptance register

6 of these 24 equal checkpoints passed (25%). This measures the checks below, including scoped local tests. It does not measure engineering hours or imply a production rollout.

|#|Checkpoint and evidence|Status|
|---|---|---|
|1|Identify production, compare branch and deployed sitemap, recover release history|COMPLETE AND VERIFIED|
|2|Check apex and www DNS and HTTPS. Both serve pages. DNS matches Hostinger at 147.93.42.162|COMPLETE AND VERIFIED|
|3|Restore committed source history in a separate checkout, verify HEAD, git fsck and record SHA-256|COMPLETE AND VERIFIED|
|4|Read-only permission review of 19 NextNearby public-schema tables. Row security on, no direct anon or authenticated grants observed. Private report and AutoCare requests without authorization returned 401|COMPLETE AND VERIFIED|
|5|Validate generated SEO inventory locally, including 4,032 sitemap targets, 247 business and 1,403 project details, zero reported issues or duplicate title groups|COMPLETE AND VERIFIED|
|6|Recheck 21 Raleigh endpoints and recover Durham agenda collection in staging. No opening or approval inferred|COMPLETE AND VERIFIED|
|7|Deploy public files, verify cache and rollback with a current Hostinger snapshot|BLOCKED|
|8|Move private API to permanent owner hostname and verify TLS, origin restrictions and authentication|BLOCKED|
|9|Restore encrypted database, active site and runtime configuration in isolation, verify offsite recovery|BLOCKED|
|10|Independent scheduling, hourly recovery, daily reports at 7 Eastern, weekly audits and safe rollback. Scripts present, host activation unverified|IMPLEMENTED — VERIFICATION REQUIRED|
|11|Retire GitHub and Render only after replacement deployment, reporting and rollback drills|BLOCKED|
|12|Session warning, bounded timeout settings and enrollment controls. Verify Apple Passwords, QR, recovery, revocation and autofill on real owner device|IMPLEMENTED — VERIFICATION REQUIRED|
|13|Owner menus, date grouping, Eastern filters, refresh, details and Copy All. Layout tests passed, authenticated interactions still need review|IN PROGRESS|
|14|Public navigation, GPS, saved towns, maps, calendars, categories, tenant, civic and road coverage. Exercise real devices and finish 10 legacy layouts|IN PROGRESS|
|15|Default counties with upcoming records, retain explicit full directory and localized counts. Verify on deployed site|IMPLEMENTED — VERIFICATION REQUIRED|
|16|Complete Spanish content, language persistence, histories, approved taglines and reciprocal language checks across production|IN PROGRESS|
|17|Expand verified coverage for every town including Wayne, Goldsboro, Wilson, Triangle, Sandhills and Fayetteville. Directory membership alone provides no monitoring|IN PROGRESS|
|18|Reconnect sources and reconcile eight date conflicts and historical 23 business flags against original evidence. Keep separate locations|IN PROGRESS|
|19|Zebulon agenda automation. Official site disallows this collector. Obtain a permitted feed or use owner-supplied documents|BLOCKED|
|20|Verify Search Console property, sitemap submission and impressions. TXT exists, new domain and prefix daily tables empty. Existing read-only scope cannot submit|BLOCKED|
|21|Choose one redirect target for www, Render and legacy Wake Watch routes after migration. Recheck canonicals, structured data, links and field performance|IN PROGRESS|
|22|Consent, returning visitor counts, retention, historical continuity and daily reporting. Origin check returned 204, ingestion and scheduled delivery remain unverified|IN PROGRESS|
|23|Sponsorship labels, profiles, comparison reports, saved searches, community moderation, live badges, alerts and digest opt-ins. Keep charges and delivery off|IN PROGRESS|
|24|Final independent iPhone, Android, tablet and desktop production acceptance and rollback rehearsal of this release|NOT STARTED|

## Evidence and next deployment

[Public site](https://explorenextnearby.com/) · [Sitemap](https://explorenextnearby.com/sitemap.xml) · [Town health](https://explorenextnearby.com/town-health.json) · [SEO](https://explorenextnearby.com/seo-health.json) · [Sources](https://explorenextnearby.com/source-health/status.json)

Live inventory has 2,830 sitemap targets, 61 checked towns and 3,163 project records including Raleigh 583 and Durham 418. The build has 550 municipal directory entries across 100 counties, with 614 county memberships and 61 town checks reporting zero broken links. Eleven counties qualify for upcoming records. These checks do not guarantee external document availability or Google indexing.

Live source snapshot has 160 rows, 98 available, 55 disconnected, four empty, two errors and one review. AutoCare counted 62 attention rows in 61 groups, 26 county fallback opportunities and 29 without one. These categories overlap. Candidate regeneration shows 99 available, zero errors, 55 disconnected, four empty and two reviews (Morrisville and Cumberland County). Durham recovered four indexes, 32 listings, 10 retry records and retained 41 minutes entries. Nine council pointer sheets matched official meeting headings, including one alias. Agenda items increased from 41 to 49. No changes to the 418 development records. Git retains previous state. Recheck from the production network.

Keep the existing [owner service](https://early-olivedrab-koala-24.hostingersite.com/) and [Render](https://nextnearby.onrender.com/) available. owner.explorenextnearby.com was unreachable. Render still serves public and traffic workloads with automatic deployments from main. GitHub still holds history, CI, collectors and scheduled workflows. Supabase remains required. No added monthly charges. Render free tier observed. Total hosting, domain renewal, database and GitHub billing unverified.

1. Authenticate Hostinger in the shared session. Snapshot the current web root, private application and configuration outside public_html. Verify database backup and isolated recovery before changes. Older ZIP or source bundle alone is insufficient.
2. Stage 63416e1b with NN_PUBLIC_ORIGIN set to the public HTTPS origin and NN_OWNER_ORIGIN to the current owner origin. Run node build-static.mjs from a clean export. Deploy only generated docs contents. The public ZIP excludes the private application. Stage the private service separately before relying on new API behavior.
3. Compare health files, language pairs, canonical destinations, consent, protected sign-in, data continuity and job logs. Restore prior snapshots on mismatch. Avoid running overlapping collectors. Confirm Search Console ownership and submit the apex sitemap through its interface. Keep valid alternate exclusions.
4. Only after successful restoration and live verification, plan redirects and seek explicit approval for service retirement.

## Changes and tests

7afee7f6 aligns report origins and owner sessions. The default idle limit is 15 minutes, total 55 minutes with a one-minute warning. 39d8f180 restores Durham evidence. 63416e1b changes county defaults. Seven GitHub checks passed at 63416e1b including Chromium and WebKit owner layout. Local Python ran 767 with one skipped and no failures. Node passed 223 checks plus seven bilingual tests. Candidate ZIP integrity passed for 4,414 files. SHA-256 is b2394f387e28e877e0b07fcba24aa5d2fd2849602d08f5cb7299cf8eaa6f9a59.

Chromium county tests passed in English and Spanish at 320, 874 and 1440 pixels across dark and light settings. Default 11, expanded 100, search narrowed to one. Run python qa_county_filter.py chromium against built docs.

### Files relative to #89 including the main merge

- RELEASE-90.md
- data/announcement-leads.json
- data/apex/state.json
- data/durham/state.json
- data/durham/summary.json
- docs/apex/index.html
- docs/counties/index.html
- docs/durham/index.html
- docs/premium-explore.js
- docs/source-health/index.html
- docs/source-health/status.json
- docs/traffic.js
- docs/transportation-data.json
- docs/transportation-geometry.json
- durham_agendas.py
- hosting-config.mjs
- municipal_directory.py
- qa_county_filter.py
- scrape.py
- test_durham_pointer.py
- tools/autocare_readonly.mjs
- traffic/autocare.mjs
- traffic/dashboard.html
- traffic/data-health.mjs
- traffic/hosting-config.test.mjs
- traffic/municipal-review.json
- traffic/owner-auth.mjs
- traffic/owner-auth.test.mjs
- traffic/owner-code-entry.test.mjs
- traffic/owner-session-ui.test.mjs
- traffic/research-recovery-summary.json
- traffic/server.mjs
