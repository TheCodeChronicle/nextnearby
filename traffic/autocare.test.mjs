import test from 'node:test';
import assert from 'node:assert/strict';
import {cadence,retry,reconcile,decide,sourceFindings,compare,autoCare,checkReference} from './autocare.mjs';
test('hourly slots, Eastern daily cutoff in both seasons and weekly catch-up',()=>{
 for(const [date,h] of [['2026-03-08',11],['2026-11-01',12]]){
  const now=Date.parse(date+'T'+h+':00:00Z');
  assert.equal(cadence(now-1).daily,false);
  assert.equal(cadence(now).daily,true);
  assert.equal(cadence(now,{daily:date,weekly:date}).weekly,false);
  assert.equal(cadence(now+7*86400000,{weekly:date}).weekly,true);
 }
});
test('limited backoff, eventual recovery and no access-denial retries',async()=>{
 let statuses=[503,502,200],waits=[];
 assert.equal((await retry(async()=>new Response('',{status:statuses.shift()}),n=>waits.push(n))).status,200);
 assert.deepEqual(waits,[1000,2000]);
 for(const status of [401,403,429,404,503]){
  let n=0;await retry(async()=>{n++;return new Response('',{status,headers:{'Retry-After':'60'}})});
  assert.equal(n,1);
 }
});
test('reversible check-day evidence never changes an original source',()=>{
 const state={},at='2026-12-27',raw={generated:at,sources:[{area:'A',source:'minutes',last_success:at,status:'available'}]};
 const before=structuredClone(raw);
 const [change]=reconcile(state,raw,at);
 assert.deepEqual(raw,before);assert.equal(change.after.value,at);
 assert.deepEqual(reconcile(state,raw,at),[]);
 decide(state,'rollback',change.id,at);reconcile(state,raw,at);
 assert.equal(Object.keys(state.repairs).length,0);
 decide(state,'approve',change.id,at);
 assert.equal(state.repairs[change.id].automatic,false);
 raw.sources[0].checked=at;
 assert.equal(reconcile(state,raw,at)[0].reason,'superseded');
 const paused={paused:true};reconcile(paused,before,at);
 assert.equal(paused.pending.length,1);
});
test('shared Durham dependency retains both sources',()=>{
 const sources=['agenda','minutes'].map(source=>({source,area:'Durham',status:'source_error',access_denials:{host:403},backups:[],issues:[]}));
 const list=sourceFindings({sourceQueue:sources},{sources});assert.equal(list.length,1);assert.match(list[0].detail,/minutes/);
});
test('different branches of a chain stay separate and disappearance is not closure',()=>{
 const raw={registry:{businesses:[{id:'a',status:'open',name:'Store'},{id:'b',name:'Store',status:'open'}]},projects:[]};
 const old=compare(raw,{});raw.registry.businesses.pop();raw.registry.businesses[0].location='123 Main';
 assert.equal(compare(raw,old).changes.length,1);
});
test('manual approval requires current evidence and revision',async()=>{
 const run=autoCare(async()=>[{revision:3,state:{}}]);
 assert.equal((await run('pause',{revision:2})).status,409);
 assert.equal((await run('approve',{revision:3,id:'unknown'})).status,409);
});
test('reject login or wrong jurisdiction pages',async()=>{
 const ref={area:'Apex',source:'Development map'};
 for(const [body,valid] of [['Apex planning',true],['Apex page not found planning',false],['Cary planning',false]]){
  assert.equal((await checkReference(ref,async()=>new Response(body,{headers:{'Content-Type':'text/html'}}))).valid,valid);
 }
});

test('owner priorities retain evidence, separate addresses and the original state',async()=>{
 const {ownerActions}=await import('./autocare.mjs');
 const rows=[{kind:'source',id:'A',detail:'not_connected'},
  {kind:'possible_duplicate_location',id:'Shop · Suite 1'},
  {kind:'possible_duplicate_location',id:'Shop · Suite 2'},
  {kind:'source',id:'B',detail:'source_error',links:['https://example.org/1']},
  {kind:'source',id:'B',detail:'HTTP 403',links:['https://example.org/2']},
  {kind:'project_date_conflict',id:'P'}];
 const before=structuredClone(rows);
 const result=ownerActions(rows);
 assert.deepEqual(rows,before);
 assert.deepEqual(result.map(r=>r.priority),[0,0,1,1,2]);
 assert.equal(result[0].links.length,2);
 assert.match(result[0].detail,/source_error.*403/);
 assert.deepEqual(ownerActions(),[]);
});
test('failed first sweep records a safe stage without losing prior evidence or overwriting a newer revision',async t=>{
 t.mock.method(globalThis,'fetch',async()=>new Response('private error',{status:404}));
 for(const accepted of [true,false]){
  let saved;
  const run=autoCare(async(path,body)=>{
   if(path==='rpc/nn_autocare_commit'){saved=body;return accepted}
   return [{revision:4,state:{paused:true,repairs:{existing:true}}}];
  });
  assert.equal((await run('run',{revision:4})).status,accepted?502:409);
  assert.equal(saved.expected,4);
  assert.equal(saved.snapshot.failureStage,'reports');
  assert.equal(saved.entry.stage,'reports');
  assert.deepEqual(saved.snapshot.repairs,{existing:true});
  assert.equal(saved.snapshot.last,undefined);
  assert(!JSON.stringify(saved).includes('private error'));
 }
});

test('Google checks distinguish unavailable storage, stale data, processing and confirmed errors',async()=>{
 const {searchCheck}=await import('./autocare.mjs');
 const base='https://explorenextnearby.com',now=Date.parse('2026-12-31T00:52Z');
 const row={checked_at:'2026-12-31T00:51Z',summary:{propertyStatus:200,sitemapStatus:200,sitemap:{path:base+'/sitemap.xml',errors:0,pending:false}}};
 assert.equal(searchCheck([row],base,now),null);
 assert.match(searchCheck(null,base,now),/Could not load/);
 assert.match(searchCheck([],base,now),/No Google report/);
 assert.match(searchCheck([row],base,now+86400000),/fresh check/);
 row.summary.sitemap.pending=true;
 assert.match(searchCheck([row],base,now),/processing/);
 row.summary.sitemap.errors=1;
 assert.match(searchCheck([row],base,now),/reported sitemap errors/);
});
