# Wayne County expansion

Foundation: seven incorporated municipalities registered as a planned market; Mount Olive retains Duplin membership. Two source-backed industrial leads staged for manual review with English and Spanish summaries. Five official or regional source entry points inventoried. No verified opening or automated feed claimed.

Remaining: community roster verification, comprehensive retail/housing/municipal research, API validation, public lead pages, bilingual acceptance, monitoring, owner dashboard, SEO review, deployment and independent verification.

## NN-WAYNE-SYNC-02: secretless sync client (2026-12-27)

Implemented: `wayne_research_sync.py` sends the archive with a short-lived GitHub OIDC token (audience `nextnearby-research-sync`), checks integrity first, retries transient failures and requires a matching readback. The receiver and production endpoint are configured. See verification below.

Run 52064525224 reported: 7 PDFs, 31 evidence rows, 12 indexed projects, 0 possible matches, 16,993-byte archive (collection status `partial`). The previously stored archive is 15,927 bytes; the database was not rechecked.

## NN-WAYNE-SYNC-03: receiver (2026-12-27)

Implemented: `POST /research-sync/wayne` on the traffic service verifies the GitHub OIDC token and archive, then calls `nn_store_research_archive`. It reuses the server's existing database secret. That secret is broad, so this is not least-privilege database access. The GitHub job holds no database credential.


## Private archive verification (2026-12-27)

Commit d6b318e5 and workflow 52111769150 stored an archive with publication disabled.
The existing OIDC job uses the production receiver directly. Set NN_WAYNE_SYNC_DISABLED=true in repository variables to pause it.
The latest artifact passed an isolated encrypted round trip and duplicate restore into SQLite. Independent PostgreSQL recovery and durable key custody remain unverified.
The Quality workspace reads only archive totals and latest successful sync counts through a current owner session. No dashboard publishing controls.

## Evidence triage and recovery drill
Reviewed the 31 unmatched excerpts from run 52111769150. DocumentCenter 510 contributes 18 planning excerpts, 8926 contributes 12 solar ordinance excerpts and 8927 contributes one ordinance excerpt. None establishes a specific project. The owner summary counts exact document, page and excerpt matches without rewriting historical records.
The recovery job uses only the workflow artifact, a temporary key and a network-isolated PostgreSQL 17 container. It checks duplicate replay, modified ciphertext rejection and exact payload recovery. This tests archive portability only. Production database disaster recovery, durable independent key custody and live owner acceptance remain separate checks.

## Verification ledger, December 27, 2026

8247dcde — Wayne recovery, sync and monitor passed in run 52127516727. Chromium and WebKit passed in runs 52127516724 and 52127516734. Production owner sign-in, archive refresh (31 policy excerpts, zero other unmatched), readiness and lock were verified. Automated local snapshot drills are distinct from offsite recovery. Independent full database restore and separate recovery-key custody remain open.
