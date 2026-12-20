# NextNearby owner sync

The owner dashboard works locally without Supabase. Only the business workspace is eligible for manual sync. Analytics, credentials, public inventory and uploaded reports are separate.

1. Use a dedicated free Supabase project. Apply traffic/vault.sql once. Check that anonymous and authenticated clients have no table access and row-level security is enabled.
2. On the Render traffic service set NN_SUPABASE_URL to the project HTTPS origin and NN_SUPABASE_SECRET to a dedicated server secret. Never put credentials in chat, the repository, or client code. The secret has broad access within the project. Keep the existing REPORT_KEY unchanged.
3. Back up the authoritative device under Backups and privacy and verify the downloaded file. Unlock the dashboard, select Encrypted cloud sync and Sync now. A blank database accepts the first device's encrypted records. On an empty second device, use the same key and sync before editing.
4. Sync before and after edits. Conflicting edits block updates. Download both copies before reviewing in separate empty browser profiles. No automatic merging. If offline, keep local backups and retry later. Sync is a single current snapshot, not a history of database backups.
5. For key rotation, preserve and verify a backup first. Restore with the previous key in a new empty browser profile unlocked using the new key. Use a fresh empty vault for the rotated copy. Never remove the only working copy.

Run node test_vault.mjs, node test_owner_intelligence.cjs, node test_partners.mjs and node test_traffic.mjs before the static build. The provider test uses a simulated REST endpoint.
