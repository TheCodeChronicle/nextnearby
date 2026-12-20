# NextNearby stability ledger · 2026-12-20

Scope is the seven numbered stability builds from December 20. A passing automation checks only its stated scope. Public deployments and private restoration are separate checks.

| Build | Changes | Evidence and remaining work |
| --- | --- | --- |
| 01 Source health | f8dc7b5b, f10e2ce5 | Freshness and access diagnostics covered by regression tests. Latest feed counts below. Source errors are unresolved upstream observations, never evidence of zero projects. |
| 02 Publication controls | 3fdcb077 | Guard and stale-branch checks ran in successful publication 50664735318 at fee39a81 and 50671331857 at e0186888. |
| 03 County reliability | e7b37c65 | Retry and preservation tests passed. An unavailable public source may still require manual review. |
| 04 Browser performance | 646444e3, b6000231 | Browser run 50671857121 passed in Chromium and WebKit. Synthetic run 50671857057 reported no budget warnings. Median search readiness 98.3 ms at 390 px and 101.8 ms at 1440 px. These are local CI measurements. |
| 05 Production monitoring | 876a8f02, e0186888 | All 11 read-only checks passed in 50671331851. Invalid date evidence now fails validation. |
| 06 Data accuracy | ff4895c5, fee39a81, bfc12330, e0186888, f87b5a27 | Open. Authority check 50671072126 reproduced all eight pairs. See below. |
| 07 Recovery | 7f3424f3, bfc12330, e0186888 | Open for full project-loss recovery. Drill 50671331840 passed 13 tests plus public restoration. Hosted snapshot verified independently as described below. |

## Municipal findings

Original values from the official authority queries in [run 50671072126](https://github.com/TheCodeChronicle/nextnearby/actions/runs/50671072126). The first date is the purported filing and the second is the action, except for the permit row. Never reverse dates to force a plausible sequence.

| Record | Original pair | Disposition |
| --- | --- | --- |
| Apex Ashburn FID 574 | 2026-07-23 / 2025-10-29 | [Town report p. 7](https://www.apexnc.org/DocumentCenter/View/405/Apex-Development-Report-PDF#page=7) lists 2024-06-03 and 2025-10-29. Narrow correction retains the GIS date in the description. |
| Cary Walker Row 22-DP-7716 | 2025-07-11 / 2023-09-12 | Application and action dates verified in the town feed. Initial application history needed. |
| Wendell CBPR-173805-2026 | 2026-07-07 issued / 2026-06-24 finaled | Wake also reports application 2026-06-17. Seek issuance and inspection history. No opening inferred. |
| Raleigh ASR-0059-2021 | 2025-08-01 / 2022-04-14 | [Signed decision](https://cityofraleigh0drupal.blob.core.usgovcloudapi.net/drupal-prod/COR15/ASR-0059-2021_AA.pdf) confirms approval. Plan sheet dates alone cannot prove receipt. |
| Raleigh SUB-0007-2022 | 2025-08-12 / 2023-03-09 | Buffaloe Reserve needs original submission history. |
| Raleigh ASR-0026-2022 | 2025-08-06 / 2022-10-26 | [Signed revision](https://cityofraleigh0drupal.blob.core.usgovcloudapi.net/drupal-prod/COR15/ASR-0026-2022_AA.pdf) dated 2026-01-02 establishes multiple actions. Keep the original submission unknown. |
| Clayton 2024-114-SP_CD | 2024-10-04 / 2024-08-21 | Long Term Care requires original versus revised plan intake. |
| Clayton 2022-195-CZM | 2025-11-05 / 2024-03-18 | Preserve on the Neuse needs zoning and subsequent filing history. |

Seven unresolved sequences remain outside trend totals. Review each when new records appear. A changed source tuple disables case-specific notes.

## Business and security audit

The initial 2,860 search records and 247 business listings had no duplicate IDs or repeated normalized business name and numbered address in the same town. Both Clayton Dunkin’ addresses were retained. The 23 tenant versus parent-stage differences require separate evidence. Open tenants can coexist with construction. No bulk status change was made. Tenant sources rechecked for Lowe's, Wegmans, Fifth Third, Mavis, Chase Wendell and Target Fuquay-Varina. The broader inventory in 50671857028 classified 918 municipal business records as unreviewed and 71 as partial evidence before reclassification. This is a review backlog, not a count of unopened stores.

Local regression passed 388 Python tests and 90 Node tests. Hosted security run 50671857050 passed 87 Node checks and canonical checks. Supabase advisors reported no health findings, informational RLS-without-policy on restricted tables and one unused index. Render startup logged a successful in-process authenticated security read. A real owner browser session with live private data remains unverified. Do not put an owner key in CI.

## Recovery boundary

The database migration is tracked in ops/nn_recovery_v1.sql and the procedure in RECOVERY.md. The 19:40:17 UTC snapshot restored all 51 rows across five application tables into temporary tables with full equality checks. Encrypted bytes were also compared after retrieval from private storage. No credentials or private backup bytes are in Git. Daily schedule 08:37 UTC, latest 14 successful captures, 4 MiB cap per encrypted copy. The automatic first scheduled execution remains to be observed. The separate encrypted copy is a one-time export. Recovery after total project loss requires independent owner custody of the Vault recovery secret, application keys and schema. No destructive production restore was attempted.

### Recovery checklist for the separate encrypted copy

The exported file contains exactly one binary pgcrypto OpenPGP symmetric message, without a text wrapper. Its plaintext is a JSON object keyed by table name. Keep the passphrase named nn_recovery_v1 in a separate owner-controlled password manager. Never send it in chat. Preserve REPORT_KEY and NN_GOOGLE_TOKEN_KEY separately for the inner encrypted payloads. Changing either key without first migrating the corresponding data could break recovery. These application secrets are excluded from database backups.

On a trusted offline system use an OpenPGP client with a private passphrase prompt and an encrypted working volume. Check the file digest against the selected capture before decrypting. Restore into an isolated, network-disabled database with no Google, email or outbound jobs enabled. Use private staging tables matching this column inventory, then compare records against the validated snapshot counts. Preserve JSON types and UTC timestamps. This inventory is for recovery staging only. It does not recreate production privileges, constraints, functions or triggers.

| Table | PostgreSQL staging columns |
| --- | --- |
| nn_owner_vault | id int4, revision uuid, payload text, updated_at timestamptz |
| nn_google_token | id int2, payload jsonb, updated_at timestamptz |
| nn_traffic_hourly | hour timestamptz, event text, page text, via text, screen text, item text, country text, total int8 |
| nn_seo_monitor | id int2, checked_at timestamptz, summary jsonb |
| nn_community_tips | id uuid, created_at timestamptz, town text, kind text, subject text, source text, status text, reviewed_at timestamptz, fingerprint text |

Before any production recovery obtain a separate approval and check schema versions, constraints, access policies, key availability, application decryption, traffic totals and pending submissions. Dispose of isolated plaintext after testing. Never execute code embedded in records.

## Publication check

Run 50671857061 published 692c9a7f after f87b5a27. The generated search index contains 2,860 projects, 247 registry businesses and seven disputed timelines. Ashburn now has June 2024 and October 2025 milestones. The Nest Townhomes, Yates Store Road and Miami Blvd Multifamily are classified as housing. Of 157 source checks, 84 available, 8 empty, 62 unconnected and 3 source errors. Investigate Durham (Meeting agendas), Durham (Meeting minutes index), Wade (Meeting minutes index). Preserve cached history during failures.

## Final source refresh and outstanding work

- 38bf351a stops alternate-identity retries on Durham and Wade denials and applies bounded transient retries for Wade minutes. All 390 local Python tests passed. Run 50672757045 passed 211 regression tests plus two SEO tests and published ec870fe8. Security run 50672757059 passed.
- The refreshed report supersedes the source totals above. Wade minutes recovered. Of 157 checks, 89 were available, 4 empty, 62 unconnected and 2 in error. Durham's HTTP 403 affects the agendas and minutes index. Preserve the archived records and wait for permitted access or an official alternative.
- be4a6220 added a deployed release check. Its first run failed during Playwright installation on Ubuntu 26.04. d3483aa4 pins the working 24.04 image. Run 50672664216 verified all 2,860 production search records against the published index and excluded seven disputed timelines. At 390 and 1440 px Chromium verified every disputed pair and displayed the deployed dashboard with an isolated authenticated report server and public review inputs. This does not validate live owner sign-in. The refreshed index at ec870fe8 is unchanged.
- Keep 06 open for unconfirmed original dates, follow-up business evidence and real owner-session verification. Keep 07 open for independent key custody, off-project disaster recovery testing and first scheduled execution. No paid services added.

## December 20 follow-up · nearby classifications and recovery

- d53fedd9 added nearby category selection. The publication guard blocked mismatched tenant evidence in 50673640871. Browser run 50673640890 exposed missing towns on nested tenants. 75ccaf96 separated listing tags from source records and restored the parent town fallback. Publication 50673935160, security 50673935187 and both browser engines in 50673935188 passed. Names alone never establish an opening.
- Official Clayton map records 171 and 219 describe two applications at the same map point. Project 2026-057-SPCD is a site plan and 2026-123-CZM is a rezoning. Nearby cards show case references so these can be distinguished without counting two confirmed openings.
- 2f57f839 added per-layer retries for transient Holly Springs errors. All 97 cached IDs survived the timeout. Run 50674456502 published 9cab739b and restored live feed availability. There are 89 available, 4 empty, 62 unconnected and two error reports (Durham agenda and minutes access). Search has 2,860 records and seven quarantined timelines. The map contains 2,628 records. Local suites passed 393 Python tests and 90 Node tests.
- At 20:07 UTC a one-time pg_cron job invoked the same capture function as the daily job. It succeeded and removed itself. The second encrypted copy passed a full temporary-table restore of 51 rows across five tables. The daily schedule remains active and unchanged. Its first regular execution is due December 21 at 08:37 UTC. No private data or credentials were sent to CI.
- Outstanding items remain the unresolved source dates, tenant reviews, Durham access, independent key custody, full disaster recovery and genuine live owner-session verification. The hosted browser test uses an isolated backend and a public test location.
