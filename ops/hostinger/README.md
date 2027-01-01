# Independent deployment (NN-HOST-01)

Status: preparation only. No production cutover is authorized by this document.
Requires a hosting plan supporting a persistent Node.js 22+ service, HTTPS, private environment variables, and scheduled jobs or a separately verified scheduler. Python 3 may be required for cached homepage generation and municipal research.

## Prepare
- Export the complete release source (not only docs/) and independent encrypted backups of database and existing recovery material. Verify restoration in an isolated environment. Store outside public_html.
- Run node ops/hostinger/verify.mjs from a clean copy. This runs isolated module tests, not full browser or production acceptance.
- In a disposable build copy, set NN_PUBLIC_ORIGIN and NN_OWNER_ORIGIN from deployment.env.example and run node build-static.mjs. Publish only generated docs/ after reviewing sitemap, robots, canonical, language links and frontend API endpoints.
- Install the private backend from the complete release tree, with start command node traffic/server.mjs. Configure the provider-assigned PORT. Do not expose traffic/, source archives or environment files in the static web root.
- Set the private runtime environment from existing verified secrets. Preserve identity pins, encryption keys and authentication settings. Never place credentials in this repository or a public archive.
- Provision the proposed owner subdomain and TLS. Register the exact new Google callback in the existing OAuth client before using it. Do not delete the old callback yet.

## Acceptance and cutover
Check the public site, owner login/MFA/logout, encrypted recovery, analytics persistence, Google property separation, community submissions, badges and bilingual pages. Confirm that legacy and new services cannot run duplicate scheduled imports or analytics writes. Migrate and test each scheduled workflow separately before enabling it. Back up source history and validate the replacement restore path before retiring any old infrastructure.

Rollback: keep the old services and their configuration intact until all acceptance checks succeed. Restore previous routing and disable the new scheduler if any critical check fails. Do not delete the repository or services before independent recovery is demonstrated.

## Independent jobs

The production owner URL is https://owner.explorenextnearby.com. Keep Google authorization and the current callback intact. Use a private Linux cron environment with Node 22+, Python 3.11+, Git and persistent local storage. Set NN_JOB_STATE and NN_SOURCE_BACKUPS to separate owner-only directories outside the website. Provision scheduler keys privately. Run only one coordinator on one host. Keep scheduling disabled until prior timers, workflows and any other writers are stopped and the database claim has been verified.

Once ready, set NN_INDEPENDENT_SCHEDULER=enabled in both backend and cron environments, enable the corresponding service flags and invoke python3 ops/hostinger/daily.py every 15 minutes. It checks Eastern time internally. The first tick in the 3 AM hour runs municipal research, 4 AM maintenance, 5 AM Google collection and 6 AM source bundle verification. The 7 AM traffic archive is separate. Source verification requires a fresh bundle and checksum from source_backup.py. It does not validate the database or replace an isolated restore. Keep the existing half-hour availability probe on only one running backend.

The private state directory holds one marker per Eastern date and job. Overlap skips a tick. If a started or unconfirmed marker remains after interruption, check server and database results before authorizing retry. An HTTP success alone does not confirm completion. A full missed hour needs owner review. Retain prior markers when moving hosts. Roll back by disabling the cron entry and checking in-flight writes before reactivating a single former scheduler.

## Independent application recovery

Use offline_recovery.py on a trusted private workstation outside hosting. Do not put keys, archives, credentials or this source tree in the public web directory. Use separate protected storage for keys and archives. Keep a separately authenticated copy of the SHA-256 digest.

The default scope is the five-table original snapshot. Use --saved-current for the encrypted 17-table scheduled snapshot. Use --expanded for older twelve-table snapshots and thirteen-table snapshots containing legacy daily SEO. Use --current for an independent read-only consistent export of 17 durable public application tables, including AutoCare state and log plus the domain and URL-prefix daily SEO tables. Do not treat an older scope as a complete current export. The export reads only the explicit table set using a preconfigured certificate-verified nextnearby_backup libpq service. It fails if row security would filter results. Never grant extra privileges to a public web role.

On the private workstation, with separate secure directories and a new archive filename for each run, use the following commands. Reuse the correct existing offline archive key if available. The keygen operation is for first setup only and refuses to overwrite an existing file.

    python offline_recovery.py keygen "$OFFLINE_KEY"
    python offline_recovery.py export "$OFFLINE_KEY" "$NEW_ARCHIVE" --current
    sha256sum "$NEW_ARCHIVE"
    python recovery_checksum_gate.py "$NEW_ARCHIVE" "$OFFLINE_KEY" "$INDEPENDENT_DIGEST" --current

Treat reported counts as archive verification only. Before cutover, test a restore in a separate disposable database with the matching schema, constraints and roles. Compare record counts and canonical row data for each table. Keep session state excluded. Arrange separate recovery for schema, Auth, role permissions, encrypted vault and Google decryption keys, external files and provider configuration. Never insert the exported data into production as a test. The application export is limited to 64 MiB and does not replace provider disaster recovery.

## Owner application ZIP

Use Node 22 and Python 3.11+. Run from the repository root with a private destination outside the repository and all public web roots. The builder reads committed HEAD only. Check the printed digest against the transferred ZIP. Run the smoke test only on a trusted archive you built.

    python3 ops/hostinger/owner_package.py /private/release
    python3 ops/hostinger/check_owner_package.py /private/release/NextNearby-owner-REVISION.zip

Hostinger settings for the owner subdomain only are Node 22.x, root ./, entry server.js, npm install, no build command or output directory. Use the Node app upload interface. Never extract into the public website. The launcher supplies permanent origin defaults. Verify existing overrides, OAuth callback and private settings without printing them. Verify Hostinger isolates the source directory from public file serving. Keep the existing scheduler mode until external job ownership and Python support are verified. The ZIP does not install cron jobs or move secrets or data.

Before release retain the prior private ZIP, configuration backup and deployment ID. Confirm the previous version can be restored and check database recovery separately. After deployment compare the dashboard build identifier, no-store and noindex headers, /health, and plain text POST /check from both production origins. Then check owner login, saved reports and persistence. If critical checks fail, restore the previous private version and matching settings, verify health and owner access again, and reconcile job claims before any retry. Never roll the database back just to change application code.

### Public site routing after recovery

Keep repository deployment off. Save a private copy of any existing public_html/.htaccess outside the web root. On explorenextnearby.com only, paste public-rules.txt once at the top of .htaccess, preserving provider rules below. Create the file if absent. Do not apply to the owner app. Run python3 ops/hostinger/check_routes.py and verify the homepage, analytics and town pages. To roll back, remove only the marked block and restore the prior file if needed. Permanent redirects may remain cached. These rules do not remove files. Review unexpected files privately before moving them.

To reproduce locally, use an isolated Apache document root with mod_rewrite and AllowOverride FileInfo, unpack PublicSite.zip there and copy public-rules.txt as .htaccess. Add placeholder files traffic/check.txt and .well-known/example. Run python3 ops/hostinger/test_public_routes.py PORT PATH_TO_ZIP df459803 from the repository.

### Separate maintenance from municipal imports

After verifying the old writer is off, configure a unique NN_AUTOCARE_SCHEDULER_KEY (at least 32 random bytes) in the private runner and backend. Set NN_AUTOCARE_SCHEDULER=enabled on both and NN_INDEPENDENT_SCHEDULER=enabled on the runner. Use the existing daily.py coordinator every 15 minutes. It schedules one maintenance run per hour and reuses the 4 AM Eastern run. Keep the previous runner disabled. Check the saved revision and Eastern timestamp. To stop, disable the flag on both sides. Leaving the new flag unset on legacy servers retains their previous behavior.

### Private runner restart recovery

Use the same local Linux report directory for each invocation of a given job. Collection, Wayne research and monitoring use advisory locks retained by active workers. The marker file stays in place after exit. Never unlink it while a runner or worker may be active. An empty lock left by an earlier version blocks migration until an operator verifies all earlier processes have stopped and archives the old lock. Before reverting the runner, stop all jobs and move the new markers aside. Locks do not coordinate separate machines or GitHub Actions.

The health monitor checks www, both analytics origins and the permanent apex redirect. It makes no production writes.
