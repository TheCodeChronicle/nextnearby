# NN-INT-02 — Assignment 33 integration

The existing protected_backup.py, offline_recovery.py, recovery_drill.py and RECOVERY.md are retained. The supplied standalone Fernet/SQLite package was evaluated locally (5 pytest tests passed); it is not a replacement for the existing authenticated archive formats, PostgreSQL snapshot job or owner-controlled recovery key custody.

Adapted improvement: recovery_checksum_gate.py validates an encrypted application archive against a separately recorded trusted SHA-256 checksum before calling the existing offline_recovery.verify function. It copies only encrypted bytes into a temporary private directory; it does not connect to a database, restore production, or alter keys or archives. The expected digest must come from an independently protected record created when the archive was exported, not from the potentially damaged archive at verification time.

On an authorized owner-controlled workstation, use the existing RECOVERY.md procedure and the supplemental command:

    python3 recovery_checksum_gate.py /private/archive.bin /separate/private/key <trusted-sha256>

Do not store keys, private archives or recovery metadata in the repository. Existing recovery and authentication policies remain unchanged. Credential rotation is a separately planned operation; do not rotate credentials based on HTTP 200 alone.

Validation: 4 local checksum-gate unit tests passed with an injected test verifier; 5 supplied package SQLite tests passed. Python compilation succeeded for the new files. The existing authenticated verifier integration and full repository regression suite still require testing. No production backup, PostgreSQL restoration, hosted snapshot schedule, or independent key custody was verified by this change.

Rollback: revert this additive integration commit; no schema, deployment or service changes.
