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
