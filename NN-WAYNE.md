# Wayne County expansion

Foundation: seven incorporated municipalities registered as a planned market; Mount Olive retains Duplin membership. Two source-backed industrial leads staged for manual review with English and Spanish summaries. Five official or regional source entry points inventoried. No verified opening or automated feed claimed.

Remaining: community roster verification, comprehensive retail/housing/municipal research, API validation, public lead pages, bilingual acceptance, monitoring, owner dashboard, SEO review, deployment and independent verification.

## NN-WAYNE-SYNC-02: secretless sync client (2026-12-27)

Implemented: `wayne_research_sync.py` sends the archive with a short-lived GitHub OIDC token (audience `nextnearby-research-sync`), checks integrity first, retries transient failures and requires a matching readback. The `sync` job is skipped until the repository variable `NN_SYNC_URL` (an address, not a secret) exists. Nothing is synchronized yet.

Receiver still required: verify the token signature, issuer, audience, expiry, repository, `ref` = `refs/heads/main` and workflow; hash the raw request body; insert idempotently into `nn_research.archives`; read back; record history. It depends on inspecting the live Supabase schema.

Run 52064525224 reported: 7 PDFs, 31 evidence rows, 12 indexed projects, 0 possible matches, 16,993-byte archive (collection status `partial`). The previously stored archive is 15,927 bytes; the database was not rechecked.

## NN-WAYNE-SYNC-03: receiver (2026-12-27)

Implemented: `POST /research-sync/wayne` on the traffic service verifies the GitHub OIDC token and archive, then calls `nn_store_research_archive`. It reuses the server's existing database secret. That secret is broad, so this is not least-privilege database access. The GitHub job holds no database credential.


## Private archive verification (2026-12-27)

Commit d6b318e5 and workflow 52111769150 stored an archive with publication disabled.
The existing OIDC job uses the production receiver directly. Set NN_WAYNE_SYNC_DISABLED=true in repository variables to pause it.
The latest artifact passed an isolated encrypted round trip and duplicate restore into SQLite. Independent PostgreSQL recovery and durable key custody remain unverified.
The Quality workspace reads only archive totals and latest successful sync counts through a current owner session. No dashboard publishing controls.
