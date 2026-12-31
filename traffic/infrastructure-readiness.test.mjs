import test from 'node:test';
import assert from 'node:assert/strict';
import {infrastructureReadiness} from './infrastructure-readiness.mjs';
const env={NN_SUPABASE_URL:'https://examplefixture.supabase.co',NN_SUPABASE_SECRET:'sb_secret_fixture01234567890'};
test('readiness uses only fixed read-only metadata probes and omits private content',async()=>{
 const calls=[];
 const d=await infrastructureReadiness({env,ownerReady:async()=>true,request:async(url,opts)=>{calls.push(url);assert.equal(opts.method,undefined);assert.equal(opts.redirect,'error');return {ok:true,json:async()=>[{updated_at:'private fixture'}]}}});
 assert.equal(calls.length,4);assert(calls.every(x=>x.includes('limit=1')&&!x.includes('payload')));
 assert.equal(d.identity,'ready');assert.equal(d.vault,'reachable');assert.equal(d.traffic,'reachable');assert.equal(d.google,'reachable');
 assert.equal(d.recovery.independentRestore,'not_verified');assert.equal(d.privacy.edgeEligibility,'not_required_for_consent_only');assert.equal(d.privacy.collectionPolicy,'consent_only');
 assert(!JSON.stringify(d).includes('private fixture'));assert(!JSON.stringify(d).includes(env.NN_SUPABASE_SECRET));
});
test('unconfigured state does not attempt network reads',async()=>{
 const d=await infrastructureReadiness({env:{},request:()=>{throw Error('unexpected request')},ownerReady:()=>{throw Error('unexpected check')}});
 assert.equal(d.identity,'not_configured');assert.equal(d.vault,'not_configured');assert.equal(d.traffic,'not_configured');
});
test('empty, malformed and failed data reads remain distinct',async()=>{
 const d=await infrastructureReadiness({env,ownerReady:async()=>{throw Error('private error')},request:async url=>url.includes('vault')?{ok:true,json:async()=>[]}:url.includes('traffic')?{ok:true,json:async()=>({})}:{ok:false},writes:{stored:2,unconfirmed:1,temporary:0}});
 assert.equal(d.identity,'unavailable');assert.equal(d.vault,'empty');assert.equal(d.traffic,'unavailable');assert.equal(d.google,'unavailable');assert.equal(d.analytics.unconfirmed,1);
 assert.equal(d.session.restartRequiresLogin,true);
});


test('persistent session readiness distinguishes flag, missing configuration, empty store and failed control read',async()=>{
 const enabled={...env,REPORT_KEY:'synthetic-fixture-key-at-least-32-characters',NN_PERSISTENT_SESSIONS:'enabled'};
 const calls=[];
 const request=async url=>{calls.push(url);return {ok:true,json:async()=>url.includes('nn_owner_sessions?')?[]:[{fixture:true}]}};
 const d=await infrastructureReadiness({env:enabled,ownerReady:async()=>true,request});
 assert.equal(d.session.status,'reachable');assert.equal(d.session.restartRequiresLogin,false);
 assert.equal(d.session.liveAcceptance,'not_verified');assert.equal(d.session.table,'empty');
 assert(calls.every(x=>!x.includes('sealed')&&!x.includes('generation')));
 const broken=await infrastructureReadiness({env:enabled,request:async url=>url.includes('nn_owner_session_control')?{ok:false}:{ok:true,json:async()=>[]}});
 assert.equal(broken.session.status,'unavailable');assert.equal(broken.session.restartRequiresLogin,null);
 const missing=await infrastructureReadiness({env:{...env,NN_PERSISTENT_SESSIONS:'enabled'},request});
 assert.equal(missing.session.status,'not_configured');assert.equal(missing.session.restartRequiresLogin,null);
});

test('legacy regional setting cannot enable basic collection',async()=>{
 const d=await infrastructureReadiness({env:{NN_BASIC_ANALYTICS_COUNTRY:'US'}});
 assert.equal(d.privacy.aggregatePolicy,'off');assert.equal(d.privacy.collectionPolicy,'consent_only');assert.equal(d.privacy.legacySettingIgnored,true);
});

test('snapshot dates and temp restore status are separate from disaster recovery',async()=>{
 const sample={active:true,daily:'2026-12-27T08:47:00Z',monthly:'2026-12-27T08:57:00Z',verified:'2026-12-27T09:12:00Z',private:'private fixture'};
 for(const [patch,expected] of [[{},'passed'],[{active:false},'disabled'],[{verified:null},'pending'],[{verified:null,daily:null},'missing'],[{monthly:'2026-12-24T08:57:00Z'},'stale'],[{daily:'bad'},'unavailable'],[{verified:'2026-12-26T10:00:00Z'},'unavailable']]){
  const d=await infrastructureReadiness({env,now:()=>Date.parse('2026-12-27T10:00:00Z'),request:async()=>Response.json([{...sample,...patch}])});
  assert.equal(d.recovery.snapshot.status,expected);
  assert.equal(d.recovery.independentRestore,'not_verified');
  assert(!JSON.stringify(d).includes('private fixture'));
 }
});

test('latest saved hour survives a counter reset without returning visitor details',async()=>{
 for(const [rows,expected] of [
  [[{hour:'2026-12-30T12:00:00-05:00',page:'private-path'}],'2026-12-30T17:00:00.000Z'],
  [[],null],[[{hour:'invalid'}],null],[[{hour:'2099-01-01T00:00:00Z'}],null]
 ]){
  let probe;
  const d=await infrastructureReadiness({env,now:()=>Date.parse('2026-12-31T00:00Z'),writes:{stored:0},request:async url=>{
   if(url.includes('nn_traffic_hourly'))probe=new URL(url);
   return {ok:true,json:async()=>rows};
  }});
  assert.equal(probe.searchParams.get('select'),'hour');
  assert.equal(probe.searchParams.get('order'),'hour.desc.nullslast');
  assert.equal(d.analytics.latestSavedHour,expected);
  assert.equal(d.analytics.stored,0);
  assert(!JSON.stringify(d).includes('private-path'));
 }
});
