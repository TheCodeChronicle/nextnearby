import {createHash} from 'node:crypto';
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {randomBytes} from 'node:crypto';
import net from 'node:net';
import {once} from 'node:events';

test('private API authorization and response security',async t=>{
 const port=await new Promise((resolve,reject)=>{
 const s=net.createServer();s.on('error',reject);s.listen(0,'127.0.0.1',()=>{const p=s.address().port;s.close(()=>resolve(p))});
 });
 const key=randomBytes(32).toString('hex');
 const child=spawn(process.execPath,[new URL('./server.mjs',import.meta.url).pathname],{env:{PATH:process.env.PATH,PORT:String(port),REPORT_KEY:key},stdio:'ignore'});
 t.after(()=>child.kill());
 const base='http://127.0.0.1:'+port;
 let ready=false;
 for(let i=0;i<100;i++){try{ready=(await fetch(base+'/health')).ok;if(ready)break}catch{}await new Promise(r=>setTimeout(r,50))}
 assert.ok(ready,'server starts');
 const root=await fetch(base+'/dashboard.html');
 assert.equal(root.status,200);
 assert.equal(root.headers.get('cache-control'),'no-store');
 assert.equal(root.headers.get('x-frame-options'),'DENY');
 assert.equal(root.headers.get('x-content-type-options'),'nosniff');
 assert.match(root.headers.get('content-security-policy'),/frame-ancestors 'none'/);
 assert.match(root.headers.get('strict-transport-security'),/max-age=/);
 const script=(await root.text()).split('<script>')[1].split('</script>')[0];
 const hash=createHash('sha256').update(script.replace(/\r\n?/g,'\n')).digest('base64');
 assert.ok(root.headers.get('content-security-policy').includes("script-src 'sha256-"+hash+"'"));
 new Function(script);
 for(const path of ['/report','/sandbox','/vault','/seo-health','/town-health','/security-health','/google/status','/google/connect','/google/disconnect','/google/report','/google/history','/google/insights','/development-review/list','/development-review/decision','/development-review/history','/municipal-sync/history','/municipal-sync/status','/municipal-sync/check','/municipal-sync/alerts','/municipal-sync/alert-review','/municipal-sync/alert-history','/municipal-sync/import']){
 const r=await fetch(base+path,{method:'POST'});assert.equal(r.status,401,path);
 }
 const r=await fetch(base+'/security-health',{method:'POST',headers:{Authorization:'Bearer '+key}});
 assert.equal(r.status,200);const data=await r.json();assert.ok(data.counts.denied>=10);
 const disabled=await fetch(base+'/google/status',{method:'POST',headers:{Authorization:'Bearer '+key}});assert.equal(disabled.status,503);
 const cb=await fetch(base+'/google/callback?code=fake&state=fake',{redirect:'manual'});assert.equal(cb.status,303);assert.match(cb.headers.get('location'),/google=failed$/);
 const invalid=await fetch(base+'/event',{method:'POST',headers:{Origin:'https://invalid.example','Content-Type':'text/plain'},body:'{}'});
 assert.equal(invalid.status,403);
 assert.equal((await fetch(base+'/security-health')).status,404);
 assert.equal((await fetch(base+'/development-review/list')).status,404);
 const queue=await fetch(base+'/development-review/list',{method:'POST',headers:{Authorization:'Bearer '+key}});
 assert.equal(queue.status,503); // no database configured in test process
 assert.equal(queue.headers.get('cache-control'),'no-store');
 // Even an enabled legacy report key cannot access review decisions or notes.
 for(const path of ['/development-review/decision','/development-review/history','/municipal-sync/history','/municipal-sync/status','/municipal-sync/check','/municipal-sync/alerts','/municipal-sync/alert-review','/municipal-sync/alert-history','/municipal-sync/import']){
  const response=await fetch(base+path,{method:'POST',headers:{Authorization:'Bearer '+key,'Content-Type':'application/json'},body:JSON.stringify({source_key:'test:fixture',expected_status:'pending',decision:'verified',note:'Synthetic test'})});
  assert.equal(response.status,401,path);
  assert.equal(response.headers.get('cache-control'),'no-store');
  assert.equal((await fetch(base+path)).status,404,path);
 }

});

test('recovery key cannot authorize private routes in retired mode',async t=>{
 const port=await new Promise((resolve,reject)=>{
  const s=net.createServer();s.on('error',reject);s.listen(0,'127.0.0.1',()=>{const p=s.address().port;s.close(()=>resolve(p))});
 });
 const key=randomBytes(32).toString('hex');
 const child=spawn(process.execPath,[new URL('./server.mjs',import.meta.url).pathname],{env:{PATH:process.env.PATH,PORT:String(port),REPORT_KEY:key,NN_LEGACY_LOGIN:'disabled'},stdio:'ignore'});
 t.after(()=>child.kill());
 const base='http://127.0.0.1:'+port;
 for(let i=0;i<100;i++){try{if((await fetch(base+'/health')).ok)break}catch{}await new Promise(r=>setTimeout(r,50))}
 for(const path of ['/report','/vault','/security-health','/google/status','/tips/list','/development-review/list','/development-review/decision','/development-review/history','/municipal-sync/history','/municipal-sync/status','/municipal-sync/check','/municipal-sync/alerts','/municipal-sync/alert-review','/municipal-sync/alert-history','/municipal-sync/import']){
  const response=await fetch(base+path,{method:'POST',headers:{Authorization:'Bearer '+key}});
  assert.equal(response.status,401,path);
 }
});

test('scheduled municipal route fails closed without dedicated scheduler credential',async t=>{
 const port=await new Promise((resolve,reject)=>{
  const s=net.createServer();s.on('error',reject);s.listen(0,'127.0.0.1',()=>{const p=s.address().port;s.close(()=>resolve(p))});
 });
 const schedulerKey=randomBytes(32).toString('hex'),ownerKey=randomBytes(32).toString('hex');
 const child=spawn(process.execPath,[new URL('./server.mjs',import.meta.url).pathname],{env:{PATH:process.env.PATH,PORT:String(port),REPORT_KEY:ownerKey,NN_LEGACY_LOGIN:'enabled',NN_MUNICIPAL_SCHEDULER_KEY:schedulerKey},stdio:'ignore'});
 t.after(()=>child.kill());
 const base='http://127.0.0.1:'+port;
 for(let i=0;i<100;i++){try{if((await fetch(base+'/health')).ok)break}catch{}await new Promise(r=>setTimeout(r,50))}
 for(const route of [base+'/municipal-sync/scheduled',base+'/autocare/scheduled']){
 for(const auth of ['', 'Bearer '+ownerKey,'Bearer incorrect']){
  const r=await fetch(route,{method:'POST',headers:{Authorization:auth}});assert.equal(r.status,401);assert.equal(r.headers.get('cache-control'),'no-store');
 }
 assert.equal((await fetch(route)).status,404);
 assert.equal((await fetch(route,{method:'POST',headers:{Authorization:'Bearer '+schedulerKey}})).status,503);
 }
 const report=await fetch(base+'/report',{method:'POST',headers:{Authorization:'Bearer '+schedulerKey}});assert.equal(report.status,401);
});

test('live analytics diagnostic works for Hostinger, rejects unrelated sites and records no event',async t=>{
 const {checkAnalytics}=await import('../tools/check-analytics.mjs');
 const server=net.createServer();
 server.listen(0,'127.0.0.1');
 await once(server,'listening');
 const port=server.address().port;
 await new Promise(resolve=>server.close(resolve));
 const child=spawn(process.execPath,[new URL('./server.mjs',import.meta.url).pathname],{env:{
  PATH:process.env.PATH,PORT:String(port),REPORT_KEY:randomBytes(32).toString('hex'),
  NN_PUBLIC_ORIGIN:'https://explorenextnearby.com',NN_OWNER_ORIGIN:'https://early-olivedrab-koala-24.hostingersite.com'
 },stdio:'ignore'});
 t.after(()=>child.kill());
 const base='http://127.0.0.1:'+port;
 for(let i=0;i<100;i++){try{if((await fetch(base+'/health')).ok)break}catch{}await new Promise(r=>setTimeout(r,50))}
 await checkAnalytics(base,(url,options)=>{
  assert.equal(url,base+'/check');
  return fetch(url,options);
 });
 const denied=await fetch(base+'/check',{method:'POST',headers:{Origin:'https://explorenextnearby.com.invalid'},body:'check'});
 assert.equal(denied.status,403);
 assert.equal(denied.headers.get('access-control-allow-origin'),null);
 await assert.rejects(checkAnalytics(base,async()=>new Response(null,{status:204})),/rejected/);
});
