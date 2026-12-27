import test from 'node:test';
import assert from 'node:assert/strict';
import {validateMunicipalEvidence} from './municipal-evidence-validation.mjs';
const valid={schema_version:1,publication_allowed:false,manual_review:true,claim_verified:false,status:'review_required',document_sha256:'a'.repeat(64),document_kind:'html',records:[{manual_review:true,claim_verified:false}]};
const encode=x=>Buffer.from(JSON.stringify(x));
test('valid review envelope and separate payload digest',()=>{
 const r=validateMunicipalEvidence(encode(valid));
 assert.equal(r.documentSha256,valid.document_sha256);
 assert.match(r.payloadSha256,/^[a-f0-9]{64}$/);
 assert.equal(r.report.publication_allowed,false);
});
test('reject malformed and publishable evidence',()=>{
 for(const change of [{publication_allowed:true},{claim_verified:true},{manual_review:false},{document_sha256:'invalid'},{records:[]},{records:[{}]},{records:[{manual_review:true,claim_verified:false,publish:true}]},{status:'extraction_failed'},{document_kind:'zip'}])
  assert.throws(()=>validateMunicipalEvidence(encode({...valid,...change})));
 for(const raw of [Buffer.alloc(0),Buffer.alloc(2000001),Buffer.from([255]),Buffer.from('not json')])
  assert.throws(()=>validateMunicipalEvidence(raw));
});
