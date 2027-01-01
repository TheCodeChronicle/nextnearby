import {test} from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';

test('external scheduler checks job result and never logs private responses',()=>{
 for(const [job,body,expected] of [
  ['google',{status:'success',history:'ok'},0],
  ['google',{status:'not_due',history:'storage_unavailable'},1],
  ['maintenance',{status:'saved'},0],['maintenance',{status:'already_checked'},0],
  ['municipal',{status:'not_claimed'},1],['municipal',{status:'success'},0],
  ['municipal',{status:'not_due'},1],['maintenance',{status:'failed'},1]
 ]){
  const script=`process.argv[2]=${JSON.stringify(job)};
   globalThis.fetch=async (url,options)=>{
    if(new URL(url).origin!=='https://owner.explorenextnearby.com'||options.redirect!=='error')throw Error();
    if(process.argv[2]==="maintenance"&&options.headers.Authorization!=="Bearer "+"dummy".repeat(9)+"care")throw Error();
    return Response.json({... ${JSON.stringify(body)},private:'sensitive-fixture'});
   };
   await import('./ops/hostinger/schedule.mjs');`;
  const secret='dummy'.repeat(9);
  const result=spawnSync(process.execPath,['--input-type=module','-e',script],{cwd:new URL('../',import.meta.url),encoding:'utf8',env:{
   NN_OWNER_ORIGIN:'https://owner.explorenextnearby.com',NN_PUBLIC_ORIGIN:'https://explorenextnearby.com',
   NN_INDEPENDENT_SCHEDULER:'enabled',NN_GOOGLE_SCHEDULER:'enabled',NN_MUNICIPAL_SCHEDULER:job==='maintenance'?'disabled':'enabled',NN_AUTOCARE_SCHEDULER:'enabled',NN_AUTOCARE_SCHEDULER_KEY:secret+'care',
   NN_GOOGLE_SCHEDULER_KEY:secret,NN_MUNICIPAL_SCHEDULER_KEY:secret
  }});
  assert.equal(result.status,expected,job+' '+body.status);
  assert.doesNotMatch(result.stdout+result.stderr,/sensitive-fixture|dummy/);
 }
});
