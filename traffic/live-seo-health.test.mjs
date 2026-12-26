import {test} from 'node:test';
import assert from 'node:assert/strict';
import {probeSite} from './live-seo-health.mjs';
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
