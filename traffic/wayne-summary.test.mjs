import test from 'node:test';
import assert from 'node:assert/strict';
import {wayneSummary} from './wayne-summary.mjs';
const env={NN_SUPABASE_URL:'https://example.invalid',NN_SUPABASE_SECRET:'fixture'};
const data={archives:2,bytes:300,review:2,policy:1,unmatched:1,lastSync:'2026-12-27T12:00:00.000Z',outcome:'inserted'};
test('only approved aggregate fields leave the server',async()=>{
 const output=await wayneSummary(env,async(url,options)=>{
  assert.equal(url.pathname,'/rest/v1/rpc/nn_wayne_archive_summary');
  assert.equal(options.redirect,'error');
  return Response.json({...data,payload:'private',sha256:'private'});
 });
 assert.deepEqual(output,data);
});
test('invalid data and failed queries do not become zero counts',async()=>{
 for(const override of [{policy:2},{policy:null},{archives:-1},{unmatched:3},{review:'1'},{lastSync:'invalid'},{outcome:'unknown'}])
  await assert.rejects(wayneSummary(env,async()=>Response.json({...data,...override})));
 await assert.rejects(wayneSummary(env,async()=>new Response(null,{status:403})));
 await assert.rejects(wayneSummary({}));
});
