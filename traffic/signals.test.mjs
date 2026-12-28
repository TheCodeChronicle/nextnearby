import test from 'node:test';
import assert from 'node:assert/strict';
import {observation} from './community-tips.mjs';
import {badgeData,badgeSvg,serveBadge} from './public-badge.mjs';
import {enrich,weekly,lead,ground,launches} from '../signals.mjs';
const town={apex:'Apex'},tip={town:'apex',route:'/businesses/shop-apex/',observation:'opening'};
const business={id:'shop-apex',name:'Shop <script>',town:'Apex',status:'open',verified:'2026-01-01'};
test('observations stay unverified, deduplicate per day and preserve location',()=>{
 const a=observation(tip,town,false,'2026-12-10');
 assert.match(a.subject,/Unverified/);
 assert.equal(a.fingerprint,observation(tip,town,false,'2026-12-10').fingerprint);
 assert.notEqual(a.fingerprint,observation({...tip,route:'/businesses/shop-2/'},town,false,'2026-12-10').fingerprint);
 for(const observationKind of ['opening','construction','closure'])assert.ok(observation({...tip,observation:observationKind},town));
 for(const change of [{route:'//example.com/'},{route:'/businesses/../'},{town:'bad'},{observation:'approved'},{status:'published'}])assert.equal(observation({...tip,...change},town),null);
 assert.ok(observation({...tip,town:'lee-county'},town));
});
test('photo opt-in permits only fixed-size pixels',()=>{
 const body={...tip,photo_rgb:'A'.repeat(76800)};
 assert.equal(observation(body,town),null);
 assert.equal(observation(body,town,true).photo_rgb.length,76800);
 assert.equal(observation({...body,photo_rgb:'!'.repeat(76800)},town,true),null);
 assert.doesNotMatch(ground('apex','project/abc',String),/type="file"/);
 assert.match(ground('apex','project/abc',String,true),/type="file"/);
});
test('badge expiry, escaping and restricted routes',async()=>{
 const current=badgeData(business,Date.parse('2026-04-01'));
 assert.equal(current.reportedOpen,true);
 assert.doesNotMatch(badgeSvg(current),/<script>/);
 assert.equal(badgeData(business,Date.parse('2026-04-02')).reportedOpen,false);
 assert.equal(badgeData({...business,status:'proposed'},Date.parse('2026-01-02')).reportedOpen,false);
 assert.equal(await serveBadge({url:'/badge/../../test.svg',method:'GET'},{},s=>s),404);
 assert.equal(launches([business],'2026-03-01',String),'');
});
test('dormancy uses known dates only, never implies cancellation',()=>{
 const r={id:'a',stage:'proposed'},months={a:{proposed:'2026-01'}};
 assert.equal(enrich(r,{},months,'2026-07-29').activity,'');
 assert.match(enrich(r,{},months,'2026-07-30').activity,/Dormant/);
 assert.equal(enrich(r,{},{} ,'2026-12-01').activity,'');
 assert.equal(enrich({...r,stage:'withdrawn'}, {},{},'2026-12-01').activity,'Withdrawn');
 assert.equal(enrich({...r,date_conflict:true},{},months,'2026-12-01').activity,'');
});
test('history retains dated transitions and digest limits seven calendar days',()=>{
 const r={id:'a',name:'TRC-11-55-26',slug:'apex',town:'Apex',stage:'approved',description:'Rezoning hearing'};
 const history={a:['2026-12-01','2026-12-02','2026-12-09'].map(date=>({id:'a',date,event:'Recorded status changed',previous_stage:'proposed',stage:'approved'}))};
 Object.assign(r,enrich(r,history,{},'2026-12-08'));
 assert.equal(r.status_history.length,2);
 const {events}=weekly([r],new Map(),'2026-12-08');
 assert.equal(events.length,1);assert.equal(events[0].topics.length,3);
 assert.equal(events[0].change,'proposed → approved');
});
test('summary approval tied to original source',()=>{
 const r={description:'',record_source:'https://example.com/doc.pdf'},review={source:r.record_source,sentence:'A proposed shop.',approved:false};
 assert.equal(lead(r,review,String),'');
 assert.match(lead(r,{...review,approved:true},String),/proposed shop/);
 assert.equal(lead(r,{...review,approved:true,source:'other'},String),'');
});
test('badge API serves only registry identities and shares one cache across formats',async t=>{
 const mock=t.mock.method(globalThis,'fetch',async url=>{
  assert.equal(url,'https://nextnearby.onrender.com/business-verification/registry.json');
  return Response.json({businesses:[business]});
 });
 const headers={},response={setHeader:(k,v)=>headers[k]=v};
 async function get(path){return serveBadge({url:path,method:'GET'},response,(code,body)=>({code,body}))}
 const svg=await get('/badge/shop-apex.svg');
 assert.equal(svg.code,200);
 assert.equal(headers['Cross-Origin-Resource-Policy'],'cross-origin');
 assert.ok(svg.body.startsWith('<svg'));
 const json=await get('/badge/shop-apex.json');
 assert.equal(JSON.parse(json.body).url,'https://nextnearby.onrender.com/businesses/shop-apex/');
 assert.equal((await get('/badge/nonexistent.json')).code,404);
 assert.equal(mock.mock.callCount(),1);
});
