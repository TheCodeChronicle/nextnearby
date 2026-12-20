import {test} from 'node:test';
import assert from 'node:assert/strict';
import {inspect,windowPT,monitor} from './seo-monitor.mjs';
test('Pacific day boundary, sitemap matching and unavailable inspections',async()=>{
 const now=Date.parse('2026-12-20T02:00:00Z');
 assert.deepEqual(windowPT(now),{start:'2026-06-23',end:'2026-12-19'});
 const base='https://nextnearby.onrender.com/';
 const out=await inspect('synthetic',async(url,options)=>{
 assert.equal(options.headers.Authorization,'Bearer synthetic');
 if(url.endsWith('/sitemaps'))return Response.json({sitemap:[{path:base+'other.xml'},{path:base+'sitemap.xml',contents:[{submitted:'6'}]}]});
 if(!options.body)return Response.json({permissionLevel:'siteOwner'});
 const body=JSON.parse(options.body);assert.equal(body.siteUrl,base);
 if(body.inspectionUrl!==base)return new Response('',{status:429});
 return Response.json({inspectionResult:{indexStatusResult:{verdict:'PASS',googleCanonical:base+'?private=test'}}});
 },now);
 assert.equal(out.sitemap.reported,6);assert.equal(out.urls[0].google,base);
 assert.equal(out.urls.filter(x=>x.status===429).length,5);
 assert(!JSON.stringify(out).includes('private'));
});
test('recent monitor snapshot avoids Google calls',async t=>{
 const before=process.env.NN_SUPABASE_URL;
 process.env.NN_SUPABASE_URL='https://sample.supabase.co';
 t.after(()=>{if(before)process.env.NN_SUPABASE_URL=before;else delete process.env.NN_SUPABASE_URL});
 let calls=0;
 const prior={checked:new Date().toISOString(),urls:[]};
 const result=await monitor('synthetic',async url=>{calls++;assert(url.includes('nn_seo_monitor'));return Response.json([{summary:prior}])},{});
 assert.deepEqual(result,prior);assert.equal(calls,1);
});