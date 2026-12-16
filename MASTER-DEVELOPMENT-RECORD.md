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
