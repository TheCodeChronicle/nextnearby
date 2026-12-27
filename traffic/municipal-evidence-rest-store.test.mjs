import test from 'node:test';
import assert from 'node:assert/strict';
import {municipalEvidenceRestStore} from './municipal-evidence-rest-store.mjs';
const env={NN_EVIDENCE_UPLOADS:'enabled',NN_SUPABASE_SECRET:'fixture-only',NN_SUPABASE_URL:'https://example.supabase.co'};
const documentSha256='a'.repeat(64);
const input={documentSha256,report:{document_sha256:documentSha256,publication_allowed:false}};
test('private transport validates destination and storage response',async()=>{
 for(const status of ['stored','duplicate','metadata_conflict']){
  const store=municipalEvidenceRestStore({env,request:async(url,options)=>{
   assert.equal(String(url),'https://example.supabase.co/rest/v1/rpc/nn_store_municipal_evidence');
   assert.equal(options.redirect,'error');
   assert.equal(options.headers.apikey,'fixture-only');
   assert.deepEqual(JSON.parse(options.body),{p_document_sha256:documentSha256,p_payload:input.report});
   return {ok:true,json:async()=>({documentSha256,status})};
  }});
  assert.deepEqual(await store(input),{documentSha256,status});
 }
});
test('disabled or invalid destination never sends a request',async()=>{
 for(const change of [{NN_EVIDENCE_UPLOADS:'disabled'},{NN_SUPABASE_URL:'http://example.supabase.co'},{NN_SUPABASE_URL:'https://example.supabase.co.invalid'},{NN_SUPABASE_URL:'https://example.supabase.co/private'}]){
  let called=false;
  const store=municipalEvidenceRestStore({env:{...env,...change},request:async()=>{called=true}});
  await assert.rejects(store(input));assert.equal(called,false);
 }
});
test('failed storage response fails closed',async()=>{
 for(const result of [{ok:false},{ok:true,json:async()=>({documentSha256:'b'.repeat(64),status:'stored'})},{ok:true,json:async()=>({documentSha256,status:'unknown'})}]){
  await assert.rejects(municipalEvidenceRestStore({env,request:async()=>result})(input));
 }
});
