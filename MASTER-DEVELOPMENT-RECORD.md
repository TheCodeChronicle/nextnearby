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
