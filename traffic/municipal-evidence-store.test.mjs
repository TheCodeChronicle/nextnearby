import test from 'node:test';
import assert from 'node:assert/strict';
import {municipalEvidenceStore} from './municipal-evidence-store.mjs';
const documentSha256='a'.repeat(64);
const report={document_sha256:documentSha256,publication_allowed:false};
test('append-only parameterized insert and readback',async()=>{
 for(const [rowCount,identical,status] of [[1,true,'stored'],[0,true,'duplicate'],[0,false,'metadata_conflict']]){
  const calls=[];
  const store=municipalEvidenceStore({query:async(sql,params)=>{
   calls.push({sql,params});
   return calls.length===1?{rowCount,rows:rowCount?[{document_sha256:documentSha256}]:[]}:{rows:[{document_sha256:documentSha256,identical}]};
  }});
  assert.equal((await store({documentSha256,report})).status,status);
  assert.equal(calls.length,2);
  assert.match(calls[0].sql,/ON CONFLICT.*DO NOTHING/);
  assert.equal(calls[0].params[0],documentSha256);
 }
});
test('invalid report and failed readback are rejected',async()=>{
 let calls=0;
 const store=municipalEvidenceStore({query:async()=>{calls++;return {rowCount:0,rows:[]}}});
 await assert.rejects(store({documentSha256,report:{...report,publication_allowed:true}}));
 assert.equal(calls,0);
 await assert.rejects(store({documentSha256,report}));
});
