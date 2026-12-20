# NextNearby recovery runbook

The public dataset recovery drill reads a specific committed Git revision and restores four public JSON files into a temporary directory, checks hashes and validates dataset structure. The weekly workflow also executes synthetic local SQLite backup and encrypted restoration tests. Neither procedure backs up or restores production Supabase or Render databases.

## Production incident procedure
1. Stop publishing faulty data; identify the last known healthy release and inspect workflow logs.
2. Preserve current evidence and verify the selected revision in a separate checkout. Run publication validation and browser regression tests before any redeployment.
3. For hosted databases, confirm provider-supported backup/export availability, access controls, and retention using the owner dashboard. Restore only to an isolated authorized target first; verify row counts, schema, authentication and audit integrity before a separately approved production recovery.
4. Never put database credentials, private exports, encryption keys or OAuth tokens in GitHub or public workflow artifacts.
5. Record the recovery point, tested scope, validation outcome and remaining gaps. No production rollback is automatic.

Production recovery point and recovery time objectives remain unverified until an authorized hosted database restoration drill is completed.
