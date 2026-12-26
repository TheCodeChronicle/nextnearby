import {test} from 'node:test';
import assert from 'node:assert/strict';
import {probeSite,regressions} from './live-seo-health.mjs';
test('fixed public probes omit credentials and distinguish redirects and failures',async()=>{
 const out=await probeSite(async(url,opts)=>{
  assert(url.startsWith('https://nextnearby.onrender.com/'));assert.equal(opts.redirect,'manual');assert(!opts.headers);
  if(url.endsWith('/robots.txt'))return new Response('Sitemap: https://nextnearby.onrender.com/sitemap.xml\n');
  if(url.endsWith('/sitemap.xml'))return new Response('<urlset></urlset>');
  if(url.endsWith('/clayton/'))return new Response(null,{status:302});
  if(url.endsWith('/local/'))throw Error('network');
  return new Response('html',{headers:{'content-length':'4'}});
 });
 assert.equal(out.pages.length,7);assert.equal(out.pages.find(x=>x.path==='/robots.txt').valid,true);assert.equal(out.pages.find(x=>x.path==='/sitemap.xml').valid,true);assert.equal(out.pages.find(x=>x.path==='/clayton/').status,302);assert.equal(out.pages.find(x=>x.path==='/local/').status,0);
});

test('regression detection distinguishes one-off failures, repeated failures and slow responses',()=>{
 const check=(status,responseMs,valid)=>({pages:[{path:'/',status,responseMs,valid}]});
 assert.equal(regressions(check(503,100),[])[0].severity,'warning');
 assert.equal(regressions(check(503,100),[check(503,100)])[0].severity,'critical');
 assert.equal(regressions(check(200,2200),[check(200,2500)])[0].kind,'slow');
 assert.equal(regressions(check(200,1600),[check(200,300),check(200,400),check(200,500)])[0].kind,'regression');
 assert.deepEqual(regressions(check(200,300),[check(200,500)]),[]);
 assert.equal(regressions(check(200,100,false),[])[0].kind,'availability');
});

import {performanceStore,summarizePerformance,incidentChanges} from './performance-store.mjs';
test('history summarizes measured checks and detects recovery',()=>{
 const checked='2026-12-25T15:00:00Z',now=Date.parse(checked);
 const a={checked,pages:[{path:'/',status:200,responseMs:200},{path:'/local/',status:503,responseMs:100}]};
 const b={checked,pages:[{path:'/',status:200,responseMs:300},{path:'/local/',status:200,responseMs:400}]};
 assert.equal(summarizePerformance([a,b],now)[0].availability,75);
 assert.equal(summarizePerformance([a,b],now)[0].meanMs,300);
 assert.deepEqual(incidentChanges(b,a),[{path:'/local/',kind:'recovered'}]);
});
test('storage writes only public probe fields to fixed database endpoint',async()=>{
 let requests=[];
 const store=performanceStore(async(url,opts)=>{requests.push({url,opts});return new Response(opts.method==='GET'?'[]':null,{status:opts.method==='GET'?200:204});},{NN_SUPABASE_URL:'https://example.supabase.co',NN_SUPABASE_SECRET:'test-only'});
 await store.read(Date.now());await store.append({checked:new Date().toISOString(),pages:[{path:'/',status:200,responseMs:100,secret:'excluded'}]});await store.prune(Date.now());
 assert.equal(requests.length,3);assert.equal(requests[1].opts.redirect,'error');assert(!requests[1].opts.body.includes('excluded'));assert(requests[2].url.includes('checked_at=lt.'));
});
