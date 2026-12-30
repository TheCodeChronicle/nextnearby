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
