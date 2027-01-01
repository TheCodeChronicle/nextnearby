# NextNearby recovery runbook

The public dataset recovery drill reads a specific committed Git revision and restores four public JSON files into a temporary directory, checks hashes and validates dataset structure. The weekly workflow also executes synthetic local SQLite backup and encrypted restoration tests. Neither procedure backs up or restores production Supabase or Render databases.

## Production incident procedure
1. Stop publishing faulty data; identify the last known healthy release and inspect workflow logs.
2. Preserve current evidence and verify the selected revision in a separate checkout. Run publication validation and browser regression tests before any redeployment.
3. For hosted databases, confirm provider-supported backup/export availability, access controls, and retention using the owner dashboard. Restore only to an isolated authorized target first; verify row counts, schema, authentication and audit integrity before a separately approved production recovery.
4. Never put database credentials, private exports, encryption keys or OAuth tokens in GitHub or public workflow artifacts.
5. Record the recovery point, tested scope, validation outcome and remaining gaps. No production rollback is automatic.

Production recovery point and recovery time objectives remain unverified until an authorized hosted database restoration drill is completed.

## Hosted application snapshots (NN-STABILITY-07)

The one-time migration in ops/nn_recovery_v1.sql installs a daily 08:37 UTC job as postgres. It encrypts a consistent logical copy of five public application tables using an independent Vault secret. Each snapshot must pass an isolated typed temporary-table restore and full row comparison before retention rotates. The latest 14 successful copies are kept. Failures including ciphertext above 4 MiB roll back the capture. Check cron.job_run_details for the nn-encrypted-snapshot-v1 job and investigate if the newest snapshot is older than 26 hours.

Run this as postgres in a private SQL session to check the newest copy. Use an explicit captured time for an earlier point. Only counts leave the drill.

    select captured, nn_recovery.drill(captured)
    from nn_recovery.snapshots order by captured desc limit 1;

This protects against application row loss while the database and Vault survive. It does not cover project loss, schema replacement, Auth, Storage or Render configuration. Keep separate owner-controlled recovery material for application encryption keys and a separate encrypted export for disaster recovery. Never replace production rows as part of a drill.

## Independent application archive

Use offline_recovery.py on an owner-controlled Unix workstation outside CI. Install the cryptography dependency used by the recovery tests and PostgreSQL psql. Configure a private libpq service named nextnearby_backup for the intended project with trusted CA, direct database hostname and owner-controlled authentication. The tool requires certificate verification and read-only access to the snapshot and its Vault secret. Never expose Vault to web roles or paste secrets into chat.

Use existing private directories outside the checkout. Keep the key on a separate encrypted volume. Generate once and safeguard a second offline key copy before relying on this archive.

    python3 offline_recovery.py keygen /media/key/nn.key
    python3 offline_recovery.py export /media/key/nn.key /media/backup/nn-YYYY-MM-DD.bin
    python3 offline_recovery.py verify /media/key/nn.key /media/backup/nn-YYYY-MM-DD.bin

Use a unique date for each export. Verification works disconnected and prints only table counts and capture time. The tool decrypts in process memory, refuses stale exports and never overwrites an existing destination. Retain 14 verified daily archives before pruning any earlier copies. This is a manual local export. No automatic off-project copies are implied.

The five-table payload keeps application-level encryption intact. Independent custody of application keys, infrastructure settings, Auth and schema backups and a full isolated application restore are still required. Never import into production for a drill.

## Persistent owner sessions rollout (corrected patch)

The feature is off unless `NN_PERSISTENT_SESSIONS=enabled`. Only MFA-complete owner sessions are stored. The existing temporary legacy login, challenges and password-reset proofs remain memory-only; rate-limit counters also remain process-local. The application keeps the CSRF proof in the open tab, so this is restart resilience, not automatic sign-in after closing or refreshing the browser.

1. Apply the **corrected** patch to a clean checkout. Do not apply the original session migration first. If it was already applied, reconcile the schema separately before proceeding.
2. Run `node --test traffic/owner-auth.test.mjs traffic/owner-sessions.test.mjs traffic/infrastructure-readiness.test.mjs` and the complete existing security and browser suites.
3. In an isolated Supabase-compatible database with the same roles and pg_cron, apply `ops/nn_owner_sessions_v1.sql` and run `ops/test_nn_owner_sessions_v1.sql`. Verify concurrent admission and scheduled cleanup. Never run that synthetic SQL test against production.
4. Apply the reviewed migration to the intended production project, verify RLS and grants, and deploy code with the feature flag unset. Confirm normal login and encrypted vault compatibility before enabling the flag on the traffic service. No change to REPORT_KEY, Google token keys or existing data is required.
5. On a trusted device, sign in with MFA. In the same open tab, verify private reads before and after a controlled Render restart. Verify the 15-minute idle and 55-minute maximum lifetimes, logout, a second sign-in, and an interrupted storage connection. Do not put owner credentials or authenticator codes in CI.
6. Review the owner-only readiness panel, actual cleanup-job execution and release logs. Reachable tables do not certify successful live authentication. Logout deletes the application session; requests already executing before revocation cannot be retroactively cancelled. A failed network logout must not be described as verified remote revocation.

Rollback: unset the feature flag and restart the traffic service. Verify memory-only sign-in. Before re-enabling, invalidate remaining persisted sessions through the private recovery-control procedure or allow all previous sessions to expire (maximum 55 minutes). Preserve application keys and existing data; never restore old session rows. The store, its generation control and analytics event receipts are ephemeral and deliberately excluded from backups. The database cap of 64 applies to persisted MFA admission through the transactional RPC; the existing separate memory-only cap remains per process. Legacy key-only access remains temporary until separately retired. An interrupted password recovery can block persistent admission for up to ten minutes; retry only after reviewing the actual recovery outcome.

## Known backup coverage gap

The v1 snapshot includes five application tables. Run `ops/nn_backup_coverage_audit.sql` to identify remaining tables and separate intentionally ephemeral data from durable data needing protection. The audit is read-only and does not expand the backup. Independent key custody, off-project restoration, Auth, Storage, schema and Render configuration recovery remain outstanding. Regional analytics eligibility and real authenticated production acceptance are also separate requirements.

## Expanded recovery v2

The original v2 migration captured twelve application tables in one statement, verifies typed temporary restores, and keeps fourteen successful encrypted snapshots. Existing v1 snapshots and schedule remain unchanged during rollout. Check `select captured,octet_length(ciphertext),nn_recovery.drill_v2(captured) from nn_recovery.snapshots_v2 order by captured desc limit 1;` privately. Maximum ciphertext is 4 MiB per snapshot. This is not independent disaster recovery; the offline exporter supports earlier v2 archives with --expanded. Never restore live sessions or overwrite production during a drill.

On the owner-controlled workstation, use `python3 offline_recovery.py export /media/key/nn.key /media/backup/nn-v2-YYYY-MM-DD.bin --saved-current` and `python3 offline_recovery.py verify /media/key/nn.key /media/backup/nn-v2-YYYY-MM-DD.bin --saved-current`. Older archives continue to verify without the flag. These commands must be performed outside CI with independently held key material; synthetic tests do not establish independent custody of production data.

The 20261231042004 migration adds AutoCare, its audit log and both production Search Console history tables to the encrypted snapshot. Use --saved-current for a saved 17-table snapshot and --current for a direct consistent export. Both require the full current table set. Use --expanded only with older 12- or 13-table archives. The in-database check restores rows to temporary tables using the existing key. Independent recovery still needs a separately encrypted export, separately held key, trusted checksum and isolated restore outside Supabase.

For rollback, run ops/rollback_recovery_history.sql in a private administrator transaction. It keeps all previous snapshots readable. Returning to the older writer stops coverage for the four additional tables.
