"""Offline restore drill for the public-source Wayne workflow artifact only."""
import json
import os
from pathlib import Path
import subprocess
import sys
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag
from wayne_research_archive import canonical, verify

def roundtrip(raw):
    envelope = verify(json.loads(raw))
    key = AESGCM.generate_key(bit_length=256)
    cipher = AESGCM(key)
    nonce = os.urandom(12)
    aad = b"wayne-drill-v1"
    sealed = cipher.encrypt(nonce, raw, aad)
    try:
        cipher.decrypt(nonce, sealed[:-1] + bytes([sealed[-1] ^ 1]), aad)
    except InvalidTag:
        pass
    else:
        raise ValueError("Modified archive accepted")
    restored = verify(json.loads(cipher.decrypt(nonce, sealed, aad)))
    if restored != envelope:
        raise ValueError("Envelope mismatch")
    return restored

def restore(raw):
    e = roundtrip(raw)
    # The disposable container has no network, persistent volumes or host DB connection.
    payload = canonical(e['payload']).hex()
    sql = """
    begin;
    create temporary table archives(
      sha256 text primary key, county text not null check(county='wayne'),
      payload text not null check(octet_length(payload) between 1 and 2000000),
      check(encode(sha256(convert_to(payload,'UTF8')),'hex')=sha256),
      check((payload::jsonb @> '{"county":"wayne","schema_version":1,"publication_allowed":false,"report":{"publication_allowed":false}}') is true)
    );
    """
    sql += ("insert into archives values ('"+e['sha256']+"','wayne',convert_from(decode('"+payload+"','hex'),'UTF8')) on conflict (sha256) do nothing;\n") * 2
    sql += """select sha256,encode(convert_to(payload,'UTF8'),'hex') from archives;
    rollback;"""
    result = subprocess.run(['docker','exec','-i','nn-restore','psql','-U','postgres','-XqAt','-v','ON_ERROR_STOP=1'],
                            input=sql, text=True, capture_output=True, timeout=60)
    if result.returncode or result.stdout.strip() != e['sha256']+'|'+payload:
        raise RuntimeError("Isolated restore or readback failed")
    print("Verified encrypted round trip, tamper rejection, duplicate-safe PostgreSQL restore and byte comparison")

if __name__ == '__main__':
    restore(Path(sys.argv[1]).read_bytes())
