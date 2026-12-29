import test from 'node:test';
import assert from 'node:assert/strict';
import {httpsOrigin} from './hosting.mjs';
test('accept explicit HTTPS origin and normalize trailing slash',()=>{
 assert.equal(httpsOrigin('https://example.com/','https://fallback.example'),'https://example.com');
 assert.equal(httpsOrigin(undefined,'https://fallback.example'),'https://fallback.example');
});
test('reject unsafe or ambiguous origins',()=>{
 for(const value of ['', 'http://example.com','https://user:pass@example.com','https://example.com/path','https://example.com/?x=1','https://example.com/#x','*']){
  assert.throws(()=>httpsOrigin(value,'https://fallback.example'));
 }
});

import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
test('preview maintenance and Google inspection use independent sites',()=>{
 execFileSync(process.execPath,['--input-type=module','-e',`
  import assert from 'node:assert/strict';
  import {inspect,sitemapPaths} from './seo-monitor.mjs';
  const xml='<urlset><loc>https://preview.example/apex/</loc><loc>https://verified.example/cary/</loc></urlset>';
  assert.deepEqual(sitemapPaths(xml),['/apex/']);
  const calls=[];
  await inspect('fixture',async (url,options)=>{
   calls.push({url,options});
   if(url.endsWith('/sitemap.xml'))return new Response(xml);
   return Response.json({});
  });
  const publicCalls=calls.filter(c=>!c.url.includes('googleapis.com'));
  assert.equal(publicCalls.length,2);
  assert.ok(publicCalls.every(c=>c.url.startsWith('https://verified.example/')&&!c.options.headers));
  const inspections=calls.filter(c=>c.options.body).map(c=>JSON.parse(c.options.body));
  assert.deepEqual(inspections.map(i=>i.inspectionUrl),['https://verified.example/cary/']);
  assert.equal(inspections[0].siteUrl,'https://verified.example/');
 `],{cwd:fileURLToPath(new URL('.',import.meta.url)),env:{...process.env,NN_PUBLIC_ORIGIN:'https://preview.example',NN_SEARCH_PROPERTY:'https://verified.example'}});
});

test('Hostinger accepts exact public domains while preserving Google and Render defaults',()=>{
 for(const [owner,configured] of [['https://early-olivedrab-koala-24.hostingersite.com',true],['https://nextnearby-traffic.onrender.com',false]]){
  const env={...process.env,NN_OWNER_ORIGIN:owner};
  delete env.NN_PUBLIC_ORIGIN;
  delete env.NN_SEARCH_PROPERTY;
  execFileSync(process.execPath,['--input-type=module','-e',`
   import assert from 'node:assert/strict';
   import {analyticsOrigins,publicOrigins,publicOrigin,searchProperty} from './hosting.mjs';
   assert.equal(searchProperty,'https://nextnearby.onrender.com/');
   assert.equal(publicOrigin,${configured}?'https://explorenextnearby.com':'https://nextnearby.onrender.com');
   for(const set of [publicOrigins,analyticsOrigins]){
    for(const prefix of ['','www.'])assert.equal(set.has('https://'+prefix+'explorenextnearby.com'),${configured});
    for(const bad of ['http://explorenextnearby.com','https://explorenextnearby.com.invalid','https://random.explorenextnearby.com','null'])assert.equal(set.has(bad),false);
   }
  `],{cwd:fileURLToPath(new URL('.',import.meta.url)),env});
 }
});
