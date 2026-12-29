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
