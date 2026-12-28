# NextNearby development record

## 2026-12-16 • main

Recovered baseline d24c9df90bc1a8236f2c998742d64504c2192e66. Inspected the available renderers, region configuration, public search dataset, saved and followed-town scripts, evidence rules, commercial logic, local admin and recovery modules via GitHub. This was a targeted recovery, not a full clone or exhaustive pipeline replay. No municipal data files, brand assets, catalog prices or public entitlements changed.

### a17c963 • private test environment

Run Python 3.12 with a new external database and synthetic identities only.

    python command_admin.py --database /tmp/nn-demo-private/test.db --account customer:demo-user --account partner:demo-partner --account admin:demo-admin

Create the private parent directory with mode 0700 first. Passwords are prompted on each startup. Visit http://127.0.0.1:8765/ on a trusted machine. Credentials and sessions are process-only. Membership and campaign associations persist by username. Never recycle a username for another identity or expose this HTTP service to a network.

- Owner edits prices and member assignments and suspends access. Admin and owner manage draft campaigns and promotional records. Customers see their own test plan and inherited features. Partners see only their assigned test campaign.
- One offer per account. Scheduled eligibility is checked on assignment. Trial and complimentary assignments fall back to Explorer after the inclusive end date. Discounts revert to the catalog. Grandfathered cents persist across catalog increases until removed. These are previews. There are no renewals or charges.
- Versioned before/after history includes the actor on member changes. Existing pricing, offer and campaign history lacks actor attribution. Stop the server before using commercial_backup.py backup, verify or restore. Restore to a new external path. Protect the database and manifest separately. No production encryption, offsite retention or disaster recovery SLA.

### 46da4b1 • public Search and isolated integrations

- Pages served byte-identical search/index.html, search/search.js and premium-explore.css on versioned requests. The directory URL initially served stale HTML. No private server deployed.
- Intelligence ranks locations and stages for current filters. Counts are records, not unique projects. My town updates compares followed records with an opt-in local snapshot on Search visits. Clearing device storage removes it. No scheduled messages, background push, email or cross-device sync.
- Search precomputes normalized strings, calculates rankings only when expanded and adds a canonical URL and description. Performance budgets, broader SEO and professional time series remain open.
- opening-reviews.json starts empty. A human editor must verify a business or municipal source explicitly confirming opening at that site. Record id, name, slug, site, authority (business or municipality), source (HTTPS URL), reviewer (public alias), checked (ISO date), decision (opened or withdrawn). Search generation requires exact site and project matches and a check within 90 days at build time. Rebuild to withdraw or expire. No automatic inference, map integration or verified opening claims.
- python municipal_stage.py reads Mebane's public ArcGIS development view, layer 1. Live staging retrieved 100 records. Check coverage, reuse terms, identity stability and overlap before publishing. Fayetteville and further NC integrations outstanding.
- sandbox_payment.py provides a separate operator probe for one unconfirmed Stripe test intent from catalog pricing. Requires NN_STRIPE_TEST_KEY, a priced plan and a stable attempt identifier. Tested with mocked HTTP only. No provider credentials used, checkout, payment method, confirmation, webhook processing, entitlement writes or billing.

### Verification and release gates

79 local unittest cases passed including HTTP role boundaries, logout, offer creation, suspension, trial expiry, grandfathering, scoped partner access, recovery, evidence safeguards, import rejection and sandbox restrictions. Chromium at 320, 390 and 1280 CSS pixels exercised generated Search using the existing 2,282-record index, filtering, analytics, snapshot persistence and a simulated new record. No horizontal overflow or page errors observed. Node syntax check passed. Hosted CI result unavailable.

Keep public access free. Production identity provisioning, MFA, secure hosted sessions, tenant isolation review, account recovery, partner self-service, independent audit retention, full regression and deployment verification remain outstanding. Keep billing and enforcement disabled pending explicit authorization, production security review, payment eligibility and commercial reuse clearance.

## 2026-12-16 • continuation from 34b1cba

Preserved the intervening automated agenda update. These notes supersede the earlier process-only credential instructions. All public features remain free, with billing and enforcement disabled.

### 475929f • identity and recovery

Single-process, synthetic loopback use only. No private service was deployed. Existing sessions stay in memory. Synthetic usernames, immutable roles, salts and scrypt digests persist in the external SQLite database. Backups now contain credential material. Store them in a protected private directory. Restoring an older copy also restores earlier credentials and suspensions. Review access and reset credentials before restarting a recovered instance.

- Back up any existing database first. Start a fresh instance with the previous example once. On subsequent launches use only --database and optional --port. The first start provisions owner and confirms passwords twice.
- Stop the server before running command_admin.py --database PATH --reset USERNAME from the trusted operator account. This replaces an existing password offline without granting a new role. Restart to sign in. Never run two instances against one database.
- Add new accounts with --account ROLE:USERNAME. Legacy memberships require explicit --link-existing ROLE:USERNAME after identity review. Never reassign one user's stored membership to another person.
- Configuration, offer, campaign and membership events now record the signed-in actor. Older audit rows use legacy. Owner sees recent identity events. Operator is a shared local designation. Backup verification checks identity versions and event continuity. This is not tamper-proof logging.

### 7e0f9b3 • live Search and municipal staging

Verified deployed /search/, /search/index.html, /search/search.js and /premium-explore.css byte-for-byte against the tested files. Search adds stage filtering, reset, side-by-side location counts, a town update count and pagination. Comparisons intentionally ignore the single-location filter. Analytics count records and do not deduplicate projects across jurisdictions.

Read-only staging returned 100 Mebane development rows, 27 Fayetteville infrastructure rows and 82 Fayetteville construction permit rows for 2026. Run municipal_stage.py with mebane, fayetteville or fayetteville-permits. Permit requests omit owner and contractor fields. The year is deliberately scoped to 2026. Some source references repeat. Use source URL and object ID together within a snapshot. No new records published. Review overlap, freshness, attribution and reuse before import.

### Regression evidence

86 local unittest cases passed. qa_search.py uses Playwright Chromium, optionally selected through NN_CHROMIUM. Widths 320, 390 and 1280 passed location count comparisons, stage selection, reset, local snapshots, 21 simulated changes across two pages, clear and overflow checks. Hosted CI status unavailable. No production authentication, hosted database, provider-side payment execution, new business opening claims or outbound alerts in this batch.

## 2026-12-16 • saved search alerts and account recovery

### 5166919 • private loopback only

Customer and partner identities can change passwords with current-password verification or generate a recovery code from Account security. Codes are high-entropy, held as hashes in server memory, single use, valid for 15 minutes and invalidated after five failed attempts. Replacement, suspension, password reset or server restart invalidates outstanding codes. Successful changes and recoveries revoke sessions and record the identity event. Owner and administrator resets remain offline. Users already locked out without a pre-generated code still require the trusted operator. This is not email recovery or MFA. No private server published.

### 054f68d • deployed public Search

Verified the live Search directory URL, index.html, search.js and premium-explore.css against the tested release bytes. Saved search alerts retain up to ten sets of filters and matching record IDs and stages in browser storage. They work without an account. Alerts show new matches and stage changes still matching the filter, including changes caused by following more towns. Counts can overlap. Removed records and departures from a filter are not reported. Review results, mark seen or remove a watch on Search. No email, background push, cross-device synchronization or billing. Shared-device users should remove saved searches when finished.

### Tests and release status

89 Python unit and HTTP integration tests passed. Node syntax passed. Local Playwright Chromium checks at 320, 390 and 1280 CSS pixels covered duplicate search suppression, stage-change simulation, opening results, acknowledgment, removal and existing search functions. The private portal test generated a code, signed out, reset a synthetic password and signed back in at each width. Added qa_portal.py and a read-only browser workflow. Hosted execution remains unconfirmed. No municipal data, prices or access restrictions changed.

## 2026-12-16 • privileged authentication, comparison tools and encrypted archives

Preserved the automated Raleigh agenda update at 7bfbb9a. No municipal source rows, prices, branding or public access settings changed.

### 8e66b39 • privileged sign-in on the private test server

The persistent portal requires passwords and TOTP for owners and admins. On startup each missing factor requires a trusted operator at a private terminal to add the displayed manual key to an authenticator and confirm a code. Keep terminal output private. Use six digits, SHA-1 and a 30-second step. Sign in using the next code after setup. Acceptance is limited to the current step. Keep clocks synchronized. A previously consumed step cannot be reused across process restarts.

Use a private directory (0700) on a Unix-like system. The adjacent .factors SQLite file contains sensitive, unencrypted authenticator keys and replay counters. Keep it private (0600), outside the checkout and apart from portable archives. Stop the server before replacing a lost factor with command_admin.py --database DB --rotate-factor USERNAME. A password reset does not remove the second factor. The local operator remains trusted. No public identity service, hosted MFA, remote recovery or production deployment.

### a8d4d86 • public Intelligence

Live /search/, /search/index.html, search/search.js and premium-explore.css matched the release bytes. Select two locations and compare by category or reported stage. Shares use each location's matching records as the denominator. Totals remain counts. Empty denominators display a dash. Downloaded CSV files contain aggregate results, generation time and filter text. Review query text before sharing. No individual municipal rows or sponsor data are exported. The source spelling “propsoed” is grouped with proposed in Search and existing snapshot comparisons only. No claim of project completion, opening, commercial reuse clearance or historical trend analysis.

### Encrypted archive and recovery • local only

Install the optional archive dependency for the utility and full tests with python -m pip install 'cryptography>=46,<51'. The old commercial_backup.py backup path still produces unencrypted copies. For AES-256-GCM authenticated archives, stop the portal, use private paths outside the checkout and keep the key separately. Example commands use KEY, DB, ARCHIVE and NEW_DB as path placeholders.

    python protected_backup.py keygen --key KEY
    python protected_backup.py archive --key KEY DB ARCHIVE
    python protected_backup.py verify --key KEY ARCHIVE
    python protected_backup.py restore --key KEY ARCHIVE NEW_DB

Generate the key once. Do not store it with the archive or lose it. Verify with the same key. Restoration requires a new filename without associated factor or SQLite sidecar files. Before resuming, review restored permissions and old password hashes and re-enroll all privileged authenticators at the trusted console. Sessions and recovery codes are not restored. Limit 64 MiB per database snapshot. The archive encrypts the portable copy only. Live databases and temporary snapshots still need protected storage. Scheduling, remote retention and production key management are outstanding.

### Verification

96 Python tests passed locally. CLI key generation, archive, verification and restore passed on a disposable database. Tests covered wrong keys, modified ciphertext, file permissions, no overwrite, factor replay, restart and rotation. Chromium checked owner login with and without a code, member recovery and public Search at 320, 390 and 1280 CSS pixels (owner login at 390). Comparison checks included shares, CSV parsing, formula neutralization, duplicate locations and empty results. Both workflow YAML files parsed. Hosted run results were unavailable. Billing and public enforcement remain disabled.

## 2026-12-16 • milestone timelines and Fayetteville historical staging

### f8bb73a • verified on GitHub Pages

Search → NextNearby Intelligence → Monthly activity now supports proposals, approvals, construction starts and completions for the last six or twelve complete calendar months against the preceding equal period. Select a month for matching project records. Filters apply to the current inventory, including current stage. This is a retrospective count of available dates for current records. It cannot reconstruct earlier inventory snapshots or prove openings. See Updates separately for first-seen and status-change observations.

The publication workflow runs publish_search.py and stages docs. Search requests milestones.json only on opening Intelligence. Mismatched IDs and unavailable feeds produce a retry control without blocking search. The new file uses existing IDs. The regenerated projects.json was byte-identical to the previous file. All 2,282 IDs matched and 1,796 records had at least one usable date. Excluded 56 placeholder values, along with any invalid, absent or future dates. No date is inferred from current status. Overlapping municipal coverage remains possible.

| Milestone | Dec 2025–May 2026 | Jun–Nov 2026 |
| --- | ---: | ---: |
| Proposal | 351 | 419 |
| Approval | 243 | 271 |
| Construction start | 26 | 72 |
| Completion | 2 | 13 |

Live directory and explicit Search HTML, script, stylesheet and milestone data matched the tested files. The timeline payload was 140,078 bytes before compression.

### Fayetteville • reviewed in staging only

Use python municipal_stage.py fayetteville-permits --year 2025 --summary for one year or python municipal_stage.py fayetteville-permits --all-years for the aggregate review. The default year remains 2026. Annual live reads returned 324, 361, 419, 382, 454, 499, 421 and 82 rows respectively for 2019 through 2026. The combined review of 2,942 source identities found no missing permit references and eight repeated reference groups across 16 rows (three groups in 2019, five in 2020). These are not necessarily duplicate projects. No rows were merged or published. Do not interpret the 2026 partial feed as a full-year slowdown. Outstanding work includes resolving ambiguous references, completeness, source overlap and commercial reuse.

### QA

116 local unittest cases passed, including newly recovered history, discovery, navigation and saved-record tests. Node syntax passed. Chromium at 320, 390 and 1280 CSS pixels checked the monthly results against independent calculations, location filtering, month selection, deferred loading and the previous Search features. The 390-pixel test also simulated a missing feed and verified retry. Private portal browser checks passed. Hosted CI results unavailable. Billing and enforcement remain disabled.

## 2026-12-16 • municipal opening reports and Saved reviews

### ead8cc2 • published and verified

Compared 16 explicit opening statements with the Town of Wendell Development Projects layer using each source object ID, name and description. Published dated municipal attributions and per-record source links on Search, Map and Saved. Search supports ?openings=1 and the filter persists in saved searches. These statements concern past openings. They do not verify current operations, opening dates or hours. No independent address-based review was added. The municipal data lacks the dedicated project address fields required by that separate review path.

Publication requires a pinned record ID and fingerprint of the reviewed location, project, stage and description. A changed fingerprint fails closed. Manual editorial decisions, including withdrawals, take precedence. Reports age out after 90 days at regeneration. The next successful published build is required to remove stale entries from Pages. No automatic renewal. Review warnings cover the last seven days, missing or changed records, future dates and expiration. Added evidence inputs to the existing publishing workflow's push paths. Hosted execution unconfirmed.

Saved projects now establish a device-local review baseline on the first Saved visit. The page prioritizes changes and supports project or town search, opening reports, missing records, individual review and batch review of the visible list only. Missing records do not imply closure. Records are displayed in batches of 24. Browser storage is required for persistence. No background notifications or account sync.

Verification compared live Search and Saved HTML, their scripts, Map script, both project indexes and shared CSS with local outputs. All matched. 2,282 Search records and 2,112 mapped records preserved. Exactly 16 rows in each gained opening evidence. Other municipal fields were compared and unchanged. 118 local unit and HTTP tests passed. Chromium at 320, 390 and 1280 pixels exercised opening filters, source links, Saved pagination, change review, missing records and map list fallback without Leaflet. Hosted CI and interactive external map tiles were not verified. Billing and public enforcement remain off.

## 2026-12-16 • 3e246e0 • Saved transfer

Saved → Move saved items between devices exports a local NextNearby-saved.json backup. Includes project IDs, followed towns and search filters with their seen-stage data. Review history and the My Towns baseline stay on the original device. No automatic synchronization, account credentials or server uploads. Files contain private interests in plain text. Transfer privately and remove unneeded copies.

Import previews merged counts before application. Duplicate items retain destination settings. Limits are 8 MiB, 5,000 saved IDs, 5,000 towns and ten alerts. A changed destination requires a fresh preview. Failed writes attempt rollback across the three browser storage keys.

118 local Python tests passed. Chromium checks at 320, 390 and 1280 pixels passed, including transfer between separate browser contexts, malformed-file rejection, preview invalidation after a local edit, town merging and alert restoration. Repository contents matched all four tested files. Hosted workflow results unavailable. No changes to billing, pricing, public access or municipal data.

Pages verification passed for /saved/ and /saved/transfer.js. Both live responses matched the tested files byte for byte.

## 2026-12-16 • 702b34e • My updates

Saved now groups changes from saved projects, followed-town snapshots and saved search alerts by project ID. A matching project appears once even if multiple sources flag it. Filter by source and load ten more entries at a time. Review state stays separate for each source. Opening the panel does not acknowledge changes. Town tracking needs a snapshot and search alerts need a saved filter. All processing remains in the browser with no account requirement, background delivery or cross-device synchronization.

Local verification passed 118 Python tests, JavaScript syntax checks and Chromium regression runs at 320, 390 and 1280 CSS pixels. The transfer test used a second browser context to simulate overlapping town and saved search changes, confirmed one combined entry and tested source filters and the My Towns deep link. Regenerating Search left the 2,282-record project index byte-identical. Hosted CI result unavailable. Billing and enforcement remain off.

Pages verification passed. Live Saved and Search HTML, both page scripts and shared explore CSS matched the tested build.

## 2026-12-16 • fa53271 • review directly in My Updates

Saved → My updates supports reviewing a single project or just the entries currently displayed. The source filter limits writes to that source. All updates acknowledges every matching source for each displayed project. It does not remove saved projects, unfollow towns or delete alerts. Undo last review restores the previous local review state before navigating away or refreshing. A later review replaces the undo opportunity. Conflicting storage changes block stale writes and undo.

118 local Python tests passed. Chromium regression runs passed at 320, 390 and 1280 CSS pixels. The separate 320-pixel browser context checked source isolation, undo, combined acknowledgment and persistence across reload. A Node check confirmed stale undo rejection. Four committed files matched local versions. No account, billing, public access or municipal data changes.

Live Saved HTML and JavaScript matched the tested files. Hosted CI results unavailable.

## 2026-12-16 • 38963dd • project links and detail view

Open a result title, saved project, update or monthly milestone entry to view that record. Search uses a #project= fragment with the existing municipal project ID. Copy link and supported native sharing exclude query parameters and local review data. Detail views show the full available description, stage, town link, optional source and reported milestone months. A missing ID does not redirect to a similar project. A link depends on the source retaining its identity. This is a client-rendered detail panel, not a separate indexed page.

118 local Python tests passed. Chromium passed at 320, 390 and 1280 CSS pixels. Tests exercised save synchronization in both directions, opening a link with unrelated filters, dialog dismissal and width. A separate browser check covered manual copy fallback, query removal, returning to Cary results and missing projects. OS share sheets were not exercised. All four committed files matched the local build. The intervening source-health update was preserved. No municipal data, billing or account changes.

GitHub Pages verification passed for the Search and Saved pages, both scripts and the shared explore stylesheet.

## 2026-12-16 • map and discovery release

2cf99f6 adds stable Search IDs for all 2,112 mapped records. Existing map fields and the count of 170 unmapped records were preserved. Project details and save controls work from the results list and Leaflet popups. Map filters support saved projects, followed towns and opening reports. Text filtering waits for a short typing pause and popup content is built on demand. Saved links to the saved-only map. Tested the list fallback at 320, 390 and 1280 CSS pixels and Leaflet popup saving and navigation at 390 pixels with external tiles blocked. Tile delivery and performance gains were not measured.

82cb53b adds a generated sitemap with 38 public destinations, homepage canonical and social metadata, WebSite structured data and regeneration tests. Personal Saved views, project fragments and planned region pages are excluded. The existing publishing workflow now runs the generator. All 38 destinations returned HTTP 200 with NextNearby content. The live sitemap, homepage, map HTML, map script, mapped data, shared CSS and Saved HTML matched tested outputs. Search engine indexing and hosted CI results remain unconfirmed. 120 local tests passed. Billing and public enforcement remain off.

## 2026-12-16 • 6e62627 • sponsorship copy review

Local synthetic portal only. A partner sees the assigned campaign preview and can suggest headline and description changes. The owner can return feedback or apply the latest revision to the unpublished test campaign. Partner submissions cannot change the destination, sponsor, price, schedule or publication state. Suggestions are scoped to the account, campaign and membership version. Any membership revision invalidates an earlier assignment for approval. Stale requests may be returned for review. Approval and campaign audit writes share one SQLite transaction. The owner can inspect the latest 100 proposal events, and backup inspection validates stored proposals.

123 Python tests passed locally. Chromium exercised separate owner and partner sessions at 390 and 320 pixels, with MFA and customer recovery checks at the previously tested sizes. Tests covered stale versions, reassignment, wrong roles, invalid feedback rollback, return and resubmission, escaped content, unchanged destination and restoration of proposal history. All seven committed files matched the workspace. Hosted CI results unavailable. No hosted partner portal, live publication, billing or commercial reuse was enabled.

## 2026-12-16 • 6596a59 • owner account directory

Local synthetic Command Center only. Owners can search usernames, campaign IDs and offer codes, then filter by role, access, effective plan and benefit status. Expiring soon includes today through seven days ahead. The summary counts all customer and partner accounts including suspended accounts. Locked rate identifies an ongoing grant without an end date. Expired identifies a stored offer that has elapsed and has not yet been replaced. Price and permissions are previews only.

The directory reads stored memberships together and renders up to 12 editors with their audit history per page. Filtering remains in server memory for the request and search values travel by POST. The directory still scans the local roster. It is not a production-scale indexed service. Unchanged existing records no longer produce a new revision or invalidate an outstanding partner proposal.

126 local Python tests passed. Chromium verified owner search, plan editing, retained filters, revision details and width at 390 pixels. Partner review, privileged MFA and customer recovery checks also passed. Seven committed files matched local versions. Hosted CI results unavailable. The public site was unchanged and billing remains disabled.

## 2026-12-16 • a11ffcd • member benefit timeline and offer preview

The private synthetic portal now displays current plan features, monthly price previews, benefit end dates and fallback prices using today's catalog. Expired discounts return to standard pricing. Temporary grants revert to Explorer. Locked grants have no scheduled end. Customers and partners can compare plans and check one code at a time. Eligibility comes from the signed-in member and existing offer rules. The preview is read-only, never stacks offers, and does not restart active grants. Only the owner assigns benefits. No checkout, renewal, charge or public paywall was enabled.

128 Python tests passed locally. Chromium checked the offer form, plan comparison and account recovery at 320, 390 and 1280 pixels, plus owner MFA, directory editing and partner approvals. All six changed files matched main. Hosted CI results unavailable. The private preview has not been deployed.

## 2026-12-16 • 6a71ad3 • owner audit timeline

Local synthetic Command Center only. View audit timeline combines identity, membership, membership pricing, offer, campaign and partner request events. Filter by partial account or record ID, exact actor, type and inclusive UTC dates. Each page shows 20 events, newest first. Expand revisions to compare selected business fields. Identity events show the role and action only. Credential material is excluded. Owner authentication and request token checks apply on every request. No separate immutable retention service or failed-login log is implied.

130 Python tests passed locally, including access restrictions, date validation, literal ID lookup and pagination. Chromium at 390 pixels verified partner request filtering and approval details. Portal recovery and offer checks also passed at 320, 390 and 1280 pixels. Six files matched the commit. Hosted CI results unavailable. No public deployment or change to billing.

## 2026-12-16 • 96a60d3 • active sessions

Private loopback portal users can inspect their own current and other sessions, end a single other session or end all other sessions. Browser estimates are derived from the user agent without retaining the raw header. The panel shows UTC sign-in time and remaining lifetime. Separate random references identify revocation targets. Session cookies and other sessions' CSRF credentials are excluded. Revocation applies on the next server request. The browser may still display an already loaded page. Sessions remain process-local and do not survive restart.

132 local Python tests passed. Separate Chromium contexts verified remote logout at 320, 390 and 1280 CSS pixels. Tests cover cross-account rejection, CSRF, stale references, current session protection, expiration and single-session revocation. The initial session count on login now uses the newly issued session. All five files matched main. Hosted CI status unavailable. No production portal deployment, billing or public changes.

## 2026-12-16 • ac03447 • Discover update count

Discover and Saved share a single project-change calculation. The homepage shows a count of distinct changed projects, a Saved navigation badge capped visually at 99+, and a direct link that opens My updates. Only counts appear on the homepage. Reading the summary does not mark updates reviewed. Device-local changes refresh across tabs. On return to a visible page or storage changes, the homepage reuses its in-memory index for up to five minutes. There is no background polling, push delivery or account synchronization. A fresh browser with no tracking skips the project index request. Saved favorites still require the first Saved visit to establish a baseline.

132 Python tests passed locally. Chromium regression tests passed at 320, 390 and 1280 pixels. A two-tab test verified one project matching multiple sources, opening the inbox, and clearing the badge after review. Also checked the absence of a project index download on an unconfigured homepage. All ten committed files matched local versions. Hosted CI status unavailable. No changes to billing, access, branding assets or municipal data.

Live Discover and Saved pages, three scripts and the shared stylesheet matched the tested files at their normal URLs.

## 2026-12-16 • 5eafac6 • immediate tracking of newly saved projects

Search results, project panels and map controls now capture the current stage and sourced opening link on save. This supersedes the previous requirement to visit Saved before tracking starts for new saves. Legacy and imported IDs without a reference snapshot still begin tracking on their first Saved visit. Removing a favorite drops its review snapshot. Saving again starts fresh. The homepage compares records on visits and eligible refreshes. No background service, account synchronization or delivery while closed.

Search and detail controls refresh across tabs and on browser history restoration. An empty Saved tab can load its first item when another tab saves it. An explicit save of an already saved item preserves unread changes. A failed snapshot write attempts to restore the previous saved IDs.

132 local Python tests and Chromium checks at 320, 390 and 1280 pixels passed. A separate simulated stage change before the first Saved visit appeared on Discover and in the inbox. The new Node regression covers duplicate saves, remove and re-save behavior, ID mismatch and storage rollback. All nine committed files matched local versions. Hosted CI results unavailable. No changes to municipal data, billing or enforcement.

Pages verification passed for the Saved page and the four changed public scripts at their normal URLs.

## 2026-12-16 • 1f91808 • automatic town tracking

Following a town on Discover now captures that town's current record stages after the index loads. Existing unread changes in other towns remain intact. Unfollowing stops that town's snapshot comparisons. Following again establishes a new baseline. If the index fails to load, the town remains followed and the feedback directs visitors to Search → My town updates for manual setup. Existing or imported follows without a snapshot still need manual setup. Updates are browser-local. No background delivery, account sync, billing or access changes.

132 local Python tests passed. Chromium at 320, 390 and 1280 pixels checked town filtering, setup, overlapping town tracking and unfollow. The 390-pixel run simulated a 503 response. The Node favorites regression passed. All six committed files matched local copies.

All five changed public files matched their tested versions on GitHub Pages.

## 2026-12-16 • Regional expansion and release verification

The coverage ledger is COVERAGE.md. The watch workflow also exports the filterable coverage-review.html artifact outside the Pages directory. Generate both with `python coverage_audit.py`. Only public planning observations are used. No accounts, subscriptions or customer storage were changed.

### Verified release

- Source commits ed7c5f3, a7ad9bc, d39c985, 8257b40, 5bbd7fc and 4914d67. Generated release 9072089. Pages served feaffcb with the updated announcement return link. The preceding Pages job was superseded. No deployment claim depends solely on an Actions status.
- Independently retrieved the homepage, directories and both new town pages. Every Mebane and Fayetteville project name appeared on its live page. The Home targets for 56 live HTML pages resolved to the root. This was an HTTP and markup check, not a mobile interaction test.
- `python verify_publication.py --live` matched 2,535 distinct search IDs to the caches, 2,209 mapped records, 326 lacking usable coordinates, 230 discovery events and 36 registry businesses. The map included 97 Mebane records. Counts change when upstream feeds refresh.
- 288 Python tests passed locally. The favorites regression passed in Node. Structural region checks passed for 143 places and seven editions. The checks do not establish every boundary or verify all listings.
- This record uses the requested December 16 reporting date. Automation also logged December 17 extraction dates on its own clock. Extraction timestamps are separate from manual checks and milestone dates.

### Research and changes

- Added 13 dated observations across 11 municipalities and corrected the Shops at Waterstone review status. Rechecked the separate Lowe's and Wegmans tenant decisions in Holly Springs. Preserved Wawa in Selma as coming soon pending post-event evidence. Classified 22 existing Angier residential records as housing so they appear in listings and search.
- Broader municipal filters added 55 Sanford, 8 Lee County, 40 Morrisville and 2 Pittsboro records. Identical source rows collapse. Separate Lee amendments remain separate applications. Two removed Raleigh cases were archived from the earlier snapshot. A disappearing row never establishes cancellation.
- Mebane now reads the city's public Developments view, layer 1, with December 2026 edits. The legacy 47-row parcel layer remains historical. Combined two pairs of mixed-use components by name and case and omitted one restricted listing. The 97 projects include 39 residential, 52 commercial/industrial and 6 other or mixed-use records. Phase-specific evidence stays in descriptions. Coordinates are GIS polygon centroids.
- Fayetteville has 13 records. Three rezoning approvals, one opening, one completed recreation facility and eight building report entries were checked. The November and December 6–12 city reports contained 104 and 33 rows respectively. No individual owner or contractor columns were published. Permit rows establish report appearances only. The city calendar uses the cityoffayetteville Legistar client.
- Fifteen regional findings were initially published separately. Full municipal records now supersede the Mebane and Fayetteville previews. Seven Chatham plats, the Alamance County NC 87 bridge and a Hope Mills directory finding remain separate from town counts.
- Daily watch extraction now records source outcomes and preserves reviewed decisions on collisions. Added encoded path, dated folder and compact date handling. Broadway returned 11 agendas, Coats 70 and Dunn one. Lillington returned 18 dated archive links with no verified packet text. The packet check warns when only metadata is available.
- Recurring Cumberland staging, Fayetteville report discovery and expansion profiling were enabled. Profiling returned 13,750 Cumberland records and 47 historical Mebane parcels. Cumberland staging returned 527 recent cases, excluded from listing totals until reviewed. Evidence availability checks rotate through approved URLs and do not establish factual verification.

### Outstanding work

The 173-row inventory includes configured municipalities, catalog places and county rollups. At the verified snapshot 34 had direct project caches. Ten had fewer than five records. Fayetteville also ranked critical because two meeting documents returned HTTP 410. Kenly had a missing May 2023 PDF (404). Continue with the ledger by jurisdiction. Cross-market places count once. Direct records, county supplements, archived cases and unverified candidates are separate.

- Prioritize Broadway, Kenly, Durham County, Coats, Archer Lodge, Dunn, Smithfield, Benson, Four Oaks and Lillington. Resolve jurisdiction before promoting county leads. Audit older statuses, mixed-use phases and absent opening evidence. Additional boundary research and comprehensive category searches remain outstanding, especially in the planned markets.
- The Fayetteville city report runner received HTTP 403 although independent reads succeeded. Investigate supported delivery options. The Fuquay-Varina Chamber returned HTTP 403. JoCo Report retrieval remains excluded by publisher policy. Review missing coordinates before mapping. Treat Lillington packet bodies, missing historical agendas and any source failures as open tasks.
- Release checks cover IDs and navigation, not factual re-verification of 2,535 projects. The separate opening registry is selective. Regional snapshots and the coverage ledger are not additional project listings.

### County cross-check and source follow-up

NCDOT returned 550 boundary rows. COUNTY-REVIEW.md lists all 143 catalog places. After adding Durham to Cary's county list, 129 municipalities matched, nine had unresolved differences and five were outside the layer as unincorporated communities. Cary's own tax page and NCDOT both confirm three counties. The July 2025 OSBM land-area table remains useful for primary county attribution. The other differences need boundary or annexation records before changing a market. Reproduce the comparison with `python county_review.py`.

The Triangle Food Blog feed URL returned a website instead of XML. Commit 3b517a6 uses the publisher's advertised RSS endpoint. Independent extraction returned well-formed RSS with zero qualifying local opening headlines. Empty results do not imply a business has closed or that no development occurred.

## 2026-12-17 • Municipal decisions and map coverage

Verified Pages release e18eb109489b82fe6c3ecc72cf5736719aa2e15d, built from b0723e6 after c9cc74a and generated update 4308130. The two watch runs and final Pages deployment succeeded. The repository ledger and filterable coverage-review artifact now report mapped and unmapped records for each location.

- Four Oaks grew from three to ten records. Commissioner minutes establish approvals for Hockaday Road (41 lots), Black Creek Road (47 lots), Old School Road (conditional approval, final count unresolved), Parkertown Road rezoning and a Public Works purchase contract. Meadow Hills annexation and the West Wellons special use request remain proposals pending votes. ETJ applications are labeled in their planning context.
- Smithfield grew from two to six records. Neuse Bluffs was denied despite a favorable staff recommendation. Other additions cover a conditional pedestrian project, planned Market Street improvements and stadium funding. A budget action and a maintenance agreement do not establish construction.
- Archer Lodge Express retains its project identity. Draft November 2 minutes in the December 7 packet supersede the old September claim. No opening inferred.
- Official service points and polygon centroids restored 212 pins across ten existing caches. Raleigh also added a mapped proposed permit during refresh. State parcel evidence located seven Carrboro, six Fayetteville and one Coats records. Carrboro requires a unique match for every listed parcel and uses the first parcel as a representative location. Pins represent sites, not exact building entrances. One Morrisville case has divergent geometries and remains unpinned.
- Validation passed 291 local Python tests, Node favorites checks and the recurring prepublication consistency check. Independent live checks matched all 2,547 IDs, 2,436 pins, 111 unmapped records, 242 discovery events, 36 registry businesses and Home targets on 56 pages. All eleven added names, the corrected approval and sampled stages were present on live pages. Navigation verification used HTTP and markup checks.
- Outstanding work includes the eight caches with fewer than five projects (Broadway, Durham County, Kenly, Archer Lodge, Coats, Dunn, Benson and Lillington), Kenly and Fayetteville agenda failures, missing or ambiguous parcel matches, the prior source and county discrepancies and pending market integrations. No user data changed.

## 2026-12-17 • Eight-location research and source visibility

### Published and independently checked

The December 17 research commit b0dfbca added 34 records. Live pages contained each added name, evidence URL and reported stage in the index. Changes included conditional decisions, denials, bid notices, older completed public facilities and utilities. These are not 34 business openings.

| Jurisdiction | Before | Now | Examples and remaining checks |
|---|---:|---:|---|
| Broadway | 1 | 5 | Crossroads plan, boutique permit, dam and sewer proposals. Confirm awards and occupancy. |
| Kenly | 1 | 6 | Multifamily vote, street and utility decisions. Check later construction and missing minutes. |
| Durham County | 1 | 5 | Shelter design and three historical facilities. Confirm construction separately from design. |
| Coats | 2 | 6 | Fiber, park and zoning items. Verify hearing outcomes. |
| Dunn | 2 | 10 | Approved campground rezoning, three denials and four utility plans. Verify actual completion. |
| Benson | 3 | 7 | Townhomes and water projects. Blackmon and Ryals permits grouped pending site evidence. |
| Lillington | 3 | 5 | Separate stormwater solicitations. Confirm awards. |
| Archer Lodge | 2 | 5 | Road, pedestrian and parking projects. Confirm parking procurement with town. |

Dunn now lists 132 dated agenda records, including 22 metadata-only links. The Coats October 29, 2026 special meeting was corrected using the agenda heading. The original filename with its year typo remains intact. Seven Durham RSS meetings are retained as metadata with retries. Independent requests for the underlying packets returned HTTP 403 or 503.

### Release verification

- Source and timeline changes b74915e, browser runner change 0561c44 and responsive fix d892da9 are included in the verified Pages release 6bb06560a2455fa2d1134f4d9ec92a27fa0d3031. Watch run 50133700537 and Pages run 50133743364 succeeded.
- Matched 765 records missing individual links against municipal datasets. Another 43 legacy HTTP links use official HTTPS record lookups on public surfaces. Seven conflicting timelines were excluded from charts and flagged for manual reconciliation. Original dates remain in the caches. Link presence does not establish that every external page is available or every status current.
- Live HTTP verification reconciled 2,584 search IDs (956 commercial and 951 housing), 2,439 map records, 145 unmapped records, 279 events and 36 registry businesses. All mapped and searchable records had HTTPS evidence links. Home targets passed on 56 pages.
- 296 Python tests and Node favorites checks passed locally. Browser regression initially failed during Chromium installation on Ubuntu 26.04. Ubuntu 24.04 restored the test and exposed homepage overflow at 320 pixels. Responsive changes passed the original width assertion. Browser run 50133700635 passed at 320, 390 and 1280 pixels including project links, search, saved data flows and portal checks.
- The current ledger has 173 areas and 1,189 agenda records across 34 configured project caches. Remaining critical flags are Durham County (combined planning service DNS failure with cache preserved), Durham (agenda documents), Kenly (missing historical agenda) and Fayetteville (unavailable meeting documents). Earlier county boundary conflicts, missing map evidence, manual opening checks, inaccessible sources and onboarding outside the configured markets remain open. No account or customer records were changed.

## 2026-12-17 • Site-wide Pages release

- Commit 0638f34 fixed two failing map tests. They now wait for a visible tile image inside Leaflet's positioning pane. Both retain layout, filter, popup and network fallback checks. Run 50136030731 passed Chromium at 320, 390 and 1280 pixels and touch WebKit at 320, 390 and 430 pixels. These are emulated viewports. Local checks passed 296 Python tests and the Node favorites suite.
- Watch run 50136032051 refreshed sources, rebuilt the configured towns, directories, homepage, search, map, saved pages, updates, business registry, histories, sitemap and coverage ledger. Generated commit 9fb65daaf7af786cb16520380846ba1e573832df deployed successfully through Pages run 50136486864.
- Independent live HTTP downloads matched Git blob hashes for all 87 public files at 9fb65da. The matching release passed Home checks on 56 pages and all 75 distinct local HTML link and asset destinations resolved. Search reconciled 2,584 projects to 2,439 mapped and 145 without verified coordinates. Updates contained 279 events and the registry had 36 businesses. Recheck a clean release checkout with python verify_publication.py --live --assets.
- Durham County regional leads recovered. COVERAGE.md still flags Durham, Fayetteville and Kenly for agenda work. The separate source health report lists 32 available, 3 empty, 2 errors and 14 unconnected sources. Remaining municipal research, coordinate verification and source repairs continue separately. This deployment changed no customer records or private services.

## 2026-12-17 • New & Upcoming Businesses

- 64da759 and f0e36cc connected the existing evidence registry to the homepage, town pages, directory, project search and map. The directory links to municipal opening reports and announcement leads. The ledger still requires individual review of research candidates before promotion.
- Verified 36 existing businesses across nine towns, with 21 recorded open, 13 announced and two coming soon. These counts reflect evidence dates and do not represent 36 new openings. All 31 linked businesses use 14 municipal project locations. Five independently sourced listings remain searchable without pins until location evidence is established. No additional projects or speculative storefronts were created.
- The second refresh retained two earlier generated HTML sections during rebase. Restored the directory links and distinct homepage highlights in 5d36702, preserving the latest updates. Monitor overlapping refreshes for stale generated content.
- 298 Python tests and Node favorites checks passed locally. Watch 50139706829 passed. Browser run 50140816092 passed Chromium and WebKit, including Chromium checks for directory filters, independent search, Gold Leaf tenant search and map lookup. Pages run 50140808336 deployed 5d36702. All 87 downloaded public files matched GitHub hashes, 56 pages passed Home checks, and all 36 listing anchors and source links were confirmed. Project totals remain 2,584 searchable and 2,439 mapped. No account data changed.

## 2026-12-17 • Business evidence and location expansion

- b8ddd08 expanded 36 registry entries to 68 across 11 municipalities. The 32 additions span signed leases, operating locations and proposed commercial projects. As checked, 23 are recorded open, 28 announced, seven coming soon, nine proposed and one under review. Sources and dates are stored per listing. No speculative opening dates were added.
- Located all five previously unmatched businesses using store locators, the Smithfield chamber listing and AddressNC. Great Clips and Tropical Smoothie Cafe have individual Wendell locations. Publix, Tractor Supply and Triumvirate link to existing records. Sanford TRC agendas and Lee parcel identifiers were used instead of an ambiguous street lookup. Shared development or industrial park markers indicate the broader site. Individual units and opening dates still need separate confirmation.
- 1a977be reconciled the internal coverage ledger with the published map. All 363 candidates were screened, with 206 primary-source checks, 93 potential existing projects, 37 registry comparisons, 14 conflicts or possible duplicates and 13 event or jurisdiction checks. These are review assignments, not verified additional developments. Direct source retrieval returned 98 HTTP 200 responses and 83 blocked responses across 181 URLs after removing fragments. Alternate evidence was used where available. Keep unresolved candidates out of automatic publication.
- 301 local Python tests passed, as did Node favorites and JS syntax checks. Chromium and WebKit run 50188596542, inventory run 50189154704 and watch run 50189154632 passed. The coverage-review artifact includes the internal candidate list. All 87 downloaded public files matched release 4e361c8 and the subsequent e3d56ec public tree. Confirmed town anchors and evidence links, exactly one map association per registry ID, 11 additional business sites excluded from municipal counts, 56 pages with Home navigation, 2,586 searchable projects, 2,450 mapped projects, 136 without coordinates and 283 updates. Pages run 50189005969 succeeded. Customer accounts and private records were untouched.

## 2026-12-17 • Cumberland County municipal pages

- 984ad59 activated Hope Mills, Spring Lake, Eastover, Stedman, Wade, Godwin, Falcon and Linden alongside Fayetteville. County reference https://www.cumberlandcountync.gov/departments/non-departmental-group/Municipalities. Falcon retains its Sampson County boundary. Other Sandhills markets still have gaps.
- Added 16 sourced records, five with mapped sites. Hope Mills has five records, Spring Lake four, Eastover two and the other five towns one each. The three Hope Mills directory entries are Planet Fitness, Caribou Coffee and Target at Camden Commons. Target is an announcement. Its marker represents the intersection, not a store entrance. State allocations are funding records and do not imply construction.
- Hope Mills and Spring Lake have agenda extraction. Eastover, Wade and Falcon use separate dated minutes indexes. The latter two have older archives. Stedman, Godwin and Linden still need agenda integrations. The county GIS returned HTTP 403 during direct local retrieval. The separate county review workflow remains staged. No unverified county cases were promoted. The shared NORCRESS study is linked on the participating towns without duplicating project counts.
- 04ec390 enabled all 42 configured locations in the map selector. Towns without coordinates link to the corresponding directory page. 304 local tests passed, including municipal geography, archive parsing and map totals. Browser run 50191297431, regional validation 50190877406 and watch 50191297114 passed. Release c174097 deployed through Pages run 50191569810. All 95 public files matched GitHub hashes, and all nine Cumberland municipalities passed homepage, regional directory, search, Home link, map selector and sitemap checks. Across 64 pages, 2,602 projects are searchable, 2,455 are mapped and 147 lack coordinates. All 71 business listings have a map association. Customer records were unchanged.

## 2026-12-18 • Harnett County and Erwin

- Source 39ed009 added Erwin and the Harnett County directory in the Triangle and Fayetteville / Sandhills regions. Five primary municipalities are linked alongside the three towns crossing the county line shown by the Harnett city limits layer. The directory links to searches across all 13 county townships and keeps commercial permit leads separate.
- Live Harnett totals are 165 records, including 95 county records, 26 in Angier, 16 in Lillington, 13 in Dunn, eight in Erwin and seven in Coats. Of these, 102 have map positions. Nine business listings span operating locations, announcements and planning stages. County capital program entries describe the reported funding or project phase. No opening is inferred from site plan approval.
- The daily Harnett check matched 73 reviewed applications using case identifiers, municipal boundaries and townships, combining duplicate geometries. Three cases remain on hold. Compare MUDEV2610-0001 with Gardner Farms, reconcile the decision dates for SUB2603-0018 and confirm geometry for SUB2610-0006. Additional cases require review before publication. Keep checking the other 63 records without coordinates. The warning about an invalid inventory during the unit test comes from the simulated failure test. The actual production refresh succeeded.
- 310 local unit tests passed along with Node checks, browser run 50300680070 and catalog run 50300680000. Watch 50300679970 produced 5673ee7. Pages 50301296928 succeeded. All 97 downloaded files matched GitHub. Verified Home navigation on 66 pages, both regional directories, Harnett township results and sitemap entries. Platform totals were 2,721 projects, 2,556 mapped, 358 updates and 79 business listings. Customer data was unchanged.

## 2026-12-18 • County and municipal directories

- Source bbc07f8 added a statewide directory at [All counties](https://nextnearby.onrender.com/counties/). All 100 counties have pages. The 550 incorporated cities, towns and villages appear under 614 county memberships. Currituck and Hyde have no incorporated municipalities in this roster. Unincorporated communities and townships are separate.
- All 612 pairs from the July 1, 2025 NC OSBM standard estimates matched the certified estimates after normalizing part labels. Added Cary in Durham from [Cary](https://www.carync.gov/services-publications/make-a-payment/taxes-and-assessments) and Holly Ridge in Pender from the [Camp Davis annexation](https://hollyridgenc.org/DocumentCenter/View/2056/February-23-2026). Source URLs and dates are in nc-municipalities.json. The roster is a reviewed snapshot.
- Added 78 incorporated places to the regional catalog, including Holly Ridge after the boundary check. Seven regions now include 216 distinct municipalities in 30 core counties and five separately classified communities. Primary and shared town listings point to one set of records. The coverage ledger retains gaps for the 175 regional municipalities without dedicated pages. Statewide, 41 municipal pages and three county datasets have dedicated tracking. No project data was inferred from population figures.
- Follow-up work includes refreshing the roster when OSBM releases new estimates, checking Rowland's pending dissolution before changing its status, and verifying boundary discrepancies against annexation records. NCDOT secondary county attributes alone were insufficient to add Spring Lake to Harnett, Stokesdale to Rockingham, Oak Ridge to Forsyth, Midland to Stanly, Belwood and High Shoals to Lincoln, Asheville to Henderson, or Chimney Rock Village and Mills River to Buncombe.
- Local checks passed for 313 unit tests, 2,205 directory links and anchors, all 167 Home targets, and publication consistency across 2,725 search records. Browser tests run in GitHub Actions because the local Chromium launcher lacks its executable.
- Browser run 50398473076 passed Chromium and WebKit checks. Regional catalog run 50398472686 and watch 50398472624 passed. The data build generated 9cb350c on main.
- Pages run 50398889535 succeeded. Independent live downloads matched the Git blobs for all 198 public files including 101 directory pages. Direct route checks returned 100 counties and the eight Harnett, nine Cumberland and twelve Moore municipalities.

## 2026-12-18 • Moore County and shared municipalities

- Source 19c7c9a added Aberdeen, Carthage, Pinehurst and Southern Pines. Watch 50443109843 published a8331b9. GitHub Pages 50443360473 and browser regression 50443109787 passed. The four town pages, county directory, search index and registry matched the live release.
- Source 2a15703 added Cameron, Candor, Foxfire, Pinebluff, Robbins, Taylortown, Vass and Whispering Pines. The [Moore County directory](https://nextnearby.onrender.com/counties/moore/) now links all twelve municipalities to dedicated records. Candor's primary county is Montgomery. The homepage lists the full Montgomery roster and both county directories share one Candor page. A town's projects may lie outside its secondary county.
- The 23 sourced records comprise six in Southern Pines, four in Aberdeen, two each in Carthage, Pinehurst and Vass, and one each in the other six towns. The directory links Whataburger, Starbucks, Nova Vita Coffee and Carthage Street Trading Co. as reported open. Aberdeen's 7 Brew is a proposal only. Whataburger's corporate location page supplies its map point. The remaining 22 lack verified coordinates.
- The initial extraction indexed 61 official agenda links across Southern Pines (21), Carthage (27), Robbins (4) and Pinebluff (9). Daily checks use CivicClerk, town packet links and first-page optical character recognition for Pinebluff scans. Cached records retain dated links. Amended Carthage packets supersede originals while preserving the original URL. Source health now reports agenda checks separately from development sources.
- Remaining work includes automated agenda intake for eight towns, case extraction and full project feeds for all twelve, confirming pending votes and starts, and following the Robbins completion target. Direct meeting file requests to Southern Pines returned HTTP 403 here. Meeting metadata and agenda links remain available. A date on an agenda indicates the meeting date only. The statewide directory now has 53 dedicated municipal pages and three county record datasets. COVERAGE.md tracks outstanding research.
- Verification included 318 local unit tests, saved-record checks, 179 Home navigation targets and checks that all 23 records appeared exactly once in search with links to evidence and matching discovery entries.
- Chromium and WebKit run 50443568765 and watch run 50443568762 passed. Release 6169a73 deployed via Pages 50443837027. All 210 live files matched GitHub. Live checks found 2,748 search records, 2,561 mapped records, 84 business listings and 387 discovery events. All 23 Moore directory records passed source and feed checks. All four connected agenda sources returned their expected counts.

## 2026-12-19 • Johnston, Chatham and Hoke county directories

- Source d0ecec9 added dedicated pages and 46 manually checked records. Wilson's Mills has 19, Siler City nine, Pine Level five, Princeton four, Micro and Raeford three apiece, Goldston two and Red Springs one. Red Springs uses its primary Robeson page in both counties. All 12 municipalities listed in Johnston, five in Chatham and two in Hoke now link to records. Statewide there are 61 municipal pages, three county datasets and 489 directory-only municipalities.
- Art’s Pizzeria in Siler City and The Corner Cut and La Isla Cafe in Raeford are linked to the business registry as open. Staff reports, dated meeting packets, county sources, company sites and reporting are linked in the records. Construction, zoning, hearing and opening evidence remain distinct. For example, Pine Level minutes record cancellation of the Hil Sher hearing only. The Siler Village changes still need confirmation from approved minutes.
- Initial municipal extraction indexed 70 agenda links (41 Siler City, 16 Micro, 13 Wilson’s Mills) and 58 minutes links (25 Pine Level, 17 Wilson’s Mills, 16 Micro). The daily workflow checks these sources. Links and meeting dates are indexed independently from project decisions. The latest 12 minutes appear on each town page. These archives are incomplete. Princeton and Red Springs blocked automated page retrieval here, Goldston returned HTTP 403 and a municipal agenda adapter for Raeford remains outstanding.
- Matched 14 AddressNC points using street and incorporated municipality, ten on the new pages and four for businesses in the Moore County rollout. The daily comparison flags missing or changed points for review without changing published coordinates. Remaining tasks include locating the other 36 projects, verifying subsequent votes and permits, onboarding project feeds and expanding low-count areas in COVERAGE.md.
- Local verification passed 324 tests, saved-record regression checks, 187 Home destinations and reconciliation of search, map, registry and discovery records.
- Chromium and WebKit run 50449136957 and refresh 50449136932 passed. Release aff3cc2 went live through Pages 50449442311. All 218 files matched GitHub. Live checks verified all 46 new records in search and discovery, every AddressNC point and all new county links. The site returned 2,793 search records, 2,574 mapped records, 87 business listings and 433 events. Durham case D2400290 dated December 18, 2024 rolled out of the 730-day window and was preserved in data/durham/project-archive.json on December 19. No cancellation was inferred.
- All four new municipal integrations and AddressNC reported success on the production runner. Existing agenda checks for Durham, Fayetteville and Kenly reported errors despite partial results. The Fuquay-Varina Chamber RSS feed also requires review.

## 2026-12-27 • NN-GROWTH-01 — Growth and Intelligence roadmap

Owner-approved strategic direction: one shared platform supporting Discover (free public discovery), Realty (property/community reports), Intelligence (professional development information), Connect (sponsors and partnerships), and Brief (personalized digests). Keep existing public access free, prices provisional, billing and entitlement enforcement disabled until separately authorized and validated.

Audit baseline: ff5ea03fe51527eeb7615acdacc5b0d582f46045. Source inspection, not production acceptance:
- property-finder.mjs lists sourced commercial development candidates, not verified listings or residential radius reports.
- project-timeline.mjs distinguishes reported milestone months from tracker observations; expand evidence per milestone and reviewed cross-source identity.
- coverage_audit.py identifies source failures, missing links/coordinates, conflicting dates, repeated names and coverage gaps. Add transparent quality indicators without implying complete municipal coverage.
- community-intelligence.mjs aggregates published records and dated activity, not demand or population growth.
- community-digest.mjs provides printable 7/30-day local digests; outbound personalized delivery is not established by this module.
- center-pages.mjs uses explicit tenant associations; absence is not vacancy evidence.
- monetization.json is test mode with billing and enforcement disabled. Existing catalog remains unchanged.
- traffic/BUILD-LEDGER.md contains unresolved UI and regression verification items; reconcile against newer CI evidence before closing.

| Build | Priority | Acceptance target | State |
| --- | --- | --- | --- |
| NN-GROWTH-01 | P1 | Consolidate roadmap and audit existing features | Initial source audit; detailed verification pending |
| NN-QUALITY-01 | P1 | Transparent town coverage indicators, missing-data handling, source freshness and internal review queue | Planned extension |
| NN-QUALITY-02 | P1 | Resolve conflicting source dates, duplicate identities and opening evidence | Existing foundations; reconcile |
| NN-UI-03 | P1 | Simplified homepage, navigation, My Towns, maps, mobile and bilingual acceptance | Existing work; verify |
| NN-INTEL-01 | P1 | Evidence-linked project lifecycle, no inferred missing stages | Existing timeline; extend |
| NN-INTEL-02 | P2 | Early filings, dated alerts and explicit proposal/approval distinctions | Planned extension |
| NN-INTEL-03 / NN-REALTY-01 | P1 | Address/radius discovery and printable source-linked community reports, no retention of private addresses by default | Planned extension |
| NN-INTEL-04 | P2 | Comparable regional record analytics with coverage caveats | Existing metrics; extend |
| NN-REALTY-02 | P2 | Accessible embeddable widgets with canonical attribution | Verify existing badge work; extend |
| NN-REALTY-03 | P3 | Brokerage tools with tenant isolation and permission checks | Planned |
| NN-BRIEF-01 | P1 | Personalized digest preferences, opt-in delivery and unsubscribe | Existing local digest; delivery pending |
| NN-COMMERCE-01/02 | P2 | Evidence-backed tenant changes, vacancies and commercial opportunities | Existing center/property pages; extend |
| NN-COMPETE-01 | P2 | Dated competitor register, public evidence, feature/pricing changes and owner-only summary | Planned |
| NN-MONETIZE-01/02 | P3 | Validate founding-member and sponsorship demand before live billing | Existing test infrastructure; no activation |
| NN-PARTNER-01 | P3 | Opt-in partner introductions and clearly labeled sponsorships | Existing infrastructure; extend |
| NN-API-01 | P3 | Licensed data access, source reuse review, quotas and security | Existing API; commercial release gated |

Release rules: preserve records, SEO, bilingual support, light/dark modes, existing owner authentication and privacy controls. Use free-tier infrastructure where practical; do not promise unlimited capacity. Keep public source links and basic facts free. No pay-to-verify, undisclosed sponsorship, inferred vacancy or inferred business opening. No private addresses or customer interests in public logs. Every implementation must record modified files, tests actually executed, commit, deployment and independent production checks. Do not mark planned or source-inspected features as production verified. Prefer batching compatible changes without bypassing release gates.

This entry records strategy and initial source audit only; no application behavior, data, prices, billing, permissions or deployment configuration changed.
