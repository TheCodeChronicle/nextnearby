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
