import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readHistory,collectHistory,missingDays,daysBefore,compact,PER_RUN} from './seo-history.mjs';
const env={NN_SUPABASE_URL:'https://sample.supabase.co',NN_SUPABASE_SECRET:'synthetic'};
const now=Date.parse('2026-12-27T20:00:00Z');
function fake({table=true,google=200,rows=[{keys:['a'],clicks:1,impressions:4,position:2}],persist=true}={}){
 const db=new Map();let calls=0;
 return {db,get calls(){return calls},request:async(url,o={})=>{
  if(url.includes('searchAnalytics')){calls++;return new Response(JSON.stringify({rows}),{status:google})}
  if(!table)return new Response('',{status:404});
  if(o.method==='POST'){const x=JSON.parse(o.body);if(persist&&!db.has(x.day))db.set(x.day,x);return new Response('')}
  if(o.method==='DELETE')return new Response('');
  const day=new URL(url).searchParams.get('day')?.slice(3);
  return Response.json([...db.keys()].filter(d=>!day||d===day).map(d=>({day:d})));
 }};
}
test('waits for settled days and skips stored ones',()=>{
 assert.equal(missingDays([],now)[0],daysBefore(now,3));
 assert.equal(missingDays([daysBefore(now,3)],now)[0],daysBefore(now,4));
});
test('saves one row per day, verifies it and never duplicates',async()=>{
 const f=fake();
 assert.equal((await collectHistory('t',f.request,now,env)).saved,PER_RUN);
 assert.equal((await collectHistory('t',f.request,now,env)).saved,PER_RUN);
 assert.equal(f.db.size,PER_RUN*2);
});
test('failed or empty Google reports store nothing',async()=>{
 const f=fake({google:500});const r=await collectHistory('t',f.request,now,env);assert.equal(f.db.size,0);assert.equal(r.reason,'Google HTTP 500');assert(f.calls<=4);
});
test('empty recent days wait, while older empty days are recorded so backfill advances',async()=>{
 const f=fake({rows:[]});await collectHistory('t',f.request,now,env);
 assert.equal(f.db.size,3);assert(!f.db.has(daysBefore(now,3)));assert(f.db.has(daysBefore(now,10)));assert.equal(f.calls,20);
 await collectHistory('t',f.request,now,env);assert.equal(f.db.size,6);
});
test('unverified writes are not reported as saved',async()=>{
 const r=await collectHistory('t',fake({persist:false}).request,now,env);
 assert.equal(r.saved,0);assert.equal(r.status,'partial');
});
test('missing table uses no Google quota',async()=>{
 const f=fake({table:false});
 assert.equal((await collectHistory('t',f.request,now,env)).status,'storage_unavailable');assert.equal(f.calls,0);
});
test('rows are bounded and invalid values dropped',()=>{
 const rows=Array.from({length:80},(_,i)=>({keys:['k'+i],clicks:0,impressions:i,position:1}));
 assert.equal(compact(rows).length,50);
 assert.equal(compact([{keys:['x'],clicks:5,impressions:1,position:1}]).length,0);
});
test('empty detail arrays stay empty even if Google has property totals for that date',async()=>{
 const f=fake({rows:[]});
 f.db.set(daysBefore(now,3),{});
 const request=(url,o)=>url.includes('searchAnalytics')&&JSON.parse(o.body).dimensions[0]==='date'
   ?Response.json({rows:[3,5].map(i=>({keys:[daysBefore(now,i)]}))}):f.request(url,o);
 await collectHistory('t',request,now,env);
 assert.deepEqual(f.db.get(daysBefore(now,4)).pages,[]);
 assert.deepEqual(f.db.get(daysBefore(now,5)).queries,[]);
});

test('each supported property uses its own history table and Google endpoint',async()=>{
 const properties=[
  ['https://nextnearby.onrender.com/','nn_seo_daily'],
  ['sc-domain:explorenextnearby.com','nn_seo_daily_domain'],
  ['https://explorenextnearby.com/','nn_seo_daily_prefix']
 ];
 const tables=new Map();
 for(const [property,table] of properties){
  const request=async(url,o={})=>{
   const u=new URL(url);
   if(u.hostname==='www.googleapis.com'){
    assert.equal(u.pathname,'/webmasters/v3/sites/'+encodeURIComponent(property)+'/searchAnalytics/query');
    return Response.json({rows:[{keys:[property],clicks:1,impressions:2,position:1}]});
   }
   assert.equal(u.hostname,'sample.supabase.co');
   assert.equal(u.pathname,'/rest/v1/'+table);
   if(!tables.has(table))tables.set(table,new Map());
   const rows=tables.get(table);
   if(o.method==='POST'){const row=JSON.parse(o.body);rows.set(row.day,row);return new Response('')}
   if(o.method==='DELETE')return new Response('');
   const day=u.searchParams.get('day')?.slice(3);
   return Response.json([...rows.values()].filter(x=>!day||x.day===day));
  };
  assert.equal((await collectHistory('synthetic',request,now,env,property)).saved,PER_RUN);
  const rows=await readHistory(request,env,property);
  assert.equal(rows.length,PER_RUN);
  assert(rows.every(x=>x.queries[0].name===property&&x.pages[0].name===property));
 }
 assert.equal(tables.size,3);
 let calls=0;const forbidden=()=>{calls++;throw Error('unexpected request')};
 await assert.rejects(collectHistory('synthetic',forbidden,now,env,'https://unapproved.example/'),/unsupported property/);
 await assert.rejects(readHistory(forbidden,env,'https://unapproved.example/'),/unsupported property/);
 assert.equal(calls,0);
});
test('null fields do not become measured zeros',()=>{
 const good={keys:['example'],clicks:0,impressions:10,position:2};
 for(const field of ['clicks','impressions','position'])assert.deepEqual(compact([{...good,[field]:null}]),[]);
 assert.equal(compact([good])[0].clicks,0);
});
