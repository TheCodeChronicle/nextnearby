# NN-AUTH-01 · Owner authentication · 2026-12-20 ET

Render deployed 4a16f580 on the traffic service. The startup check matched the confirmed account against both identity pins. No account recreation, database migration, subscription change or rotation of encryption keys was required.

| Build | Implemented and checked | Acceptance still open |
| --- | --- | --- |
| 01A | Server-side password grant, pinned owner, secure cookie with memory-only proof, attempt limits, temporary recovery access. | Second sign-in after logout. |
| 01B | Legacy AES-GCM derivation retained independently of the password. Synthetic old ciphertext decrypted after both login methods. Local tests passed encrypted restore, wrong-key protection, sync and conflict preservation. Read-only production checks found the vault, Google token and two encrypted snapshots. | Confirm expected records on a trusted device and connected Search Console status in the new session. Counts alone cannot verify decryption. |
| 01C | Authenticator enrollment and AAL2 verification, reset restricted to recovery key plus enrolled factor, 15-minute idle lock, 55-minute session ceiling, logout and autofill fields. | Physical iPhone autofill. Production password was intentionally left unchanged. |

## Verification

The owner confirmed successful production sign-in. Independent read-only checks confirmed verified TOTP enrollment and a post-deployment AAL2 session.

- Local Node suite passed 96 tests. The owner intelligence script passed offline and manual sync checks.
- Deployment run 50699730884 checked live HTML and security headers with isolated dashboard data at 390 and 1440 pixels.
- Browser run 50699716193 stalled in WebKit using intercepted cookies. d8eabd70 replaced that test with loopback TLS and a synthetic Supabase provider. No live sign-in attempts are made by CI.
- Browser run 50700084151 passed Chromium and WebKit, including invalid password and code, setup, successful challenge, reset, lock, recovery login and dashboard controls. Security run 50700205962 passed 93 checks.
- 7eb7ef7c added production denial checks. Release run 50700206059 confirmed GET rejection on all five sign-in and recovery routes, 401 for anonymous session, report, vault and Google status requests and both viewport checks.

## Operating constraints

Session state and attempt counters reside in the current Render process. A restart requires signing in again and resets those counters. Logout removes the application session immediately on receipt and requests Supabase revocation. Never place passwords, one-time codes, enrollment images, key material or real owner exports in tickets or test fixtures.

Existing direct REPORT_KEY clients and the temporary recovery form can still open private reports without an authenticator. Protect this key as full owner access. Do not rotate or delete it to retire login. It still protects the original vault. After owner acceptance, replace the recovery dependency and retire both legacy authorization paths separately from encryption. Preserve the Google token key and backup secrets. See [recovery procedures](STABILITY.md).

