import test from 'node:test';
import assert from 'node:assert/strict';
import {municipalEvidenceReceiver} from './municipal-evidence-receiver.mjs';
const doc='a'.repeat(64);
const raw=Buffer.from(JSON.stringify({schema_version:1,document_sha256:doc,document_kind:'html',status:'review_required',publication_allowed:false,manual_review:true,claim_verified:false,records:[{manual_review:true,claim_verified:false}]}));
test('valid evidence and conflicts',async()=>{
 for(const [status,code] of [['stored',200],['duplicate',200],['metadata_conflict',409]]){
  const receive=municipalEvidenceReceiver({store:async input=>{
   assert.equal(input.documentSha256,doc);
   assert.equal(input.report.publication_allowed,false);
   return {documentSha256:doc,status};
  }});
  assert.equal((await receive(raw)).status,code);
 }
});
test('invalid input never reaches storage',async()=>{
 let called=false;
 const receive=municipalEvidenceReceiver({store:async()=>{called=true}});
 assert.equal((await receive(Buffer.from('{}'))).status,400);
 assert.equal(called,false);
});
test('storage failures and incorrect readback fail closed',async()=>{
 for(const store of [async()=>{throw Error('unavailable')},async()=>({documentSha256:'b'.repeat(64),status:'stored'})]){
  const result=await municipalEvidenceReceiver({store})(raw);
  assert.ok([502,503].includes(result.status));
 }
});
