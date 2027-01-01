import {test} from 'node:test';
import assert from 'node:assert/strict';
import {snapshot,dailyPaths,expandedPaths,indexingAction,sitemapPaths,inventoryBatch,mergeInventory,inspect,windowPT,monitor,inventoryHistory} from './seo-monitor.mjs';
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
 assert.equal(out.urls.filter(x=>x.status===429).length,3);
 assert.equal(out.planned,6);
 assert(!JSON.stringify(out).includes('private'));
});
test('recent monitor snapshot avoids Google calls',async t=>{
 const before=process.env.NN_SUPABASE_URL;
 process.env.NN_SUPABASE_URL='https://sample.supabase.co';
 t.after(()=>{if(before)process.env.NN_SUPABASE_URL=before;else delete process.env.NN_SUPABASE_URL});
 let calls=0;
 const prior={version:14,checked:new Date().toISOString(),urls:[]};
 const result=await monitor('synthetic',async url=>{calls++;assert(url.includes('nn_seo_monitor'));return Response.json([{summary:prior}])},{});
 assert.deepEqual(result,prior);assert.equal(calls,1);
});
test('daily inspection pool accepts only production paths and separates public and Google requests',async()=>{
 const inventory={town:['../private','angier','dunn','clayton'],county:['counties/wake'],project:['project/'+'a'.repeat(32)],development:['developments/sample'],business:['businesses/test','businesses/dunkin--clayton','https://invalid.example']};
 const first=dailyPaths(inventory,0);
 assert.equal(first.length,11);assert.equal(new Set(first).size,11);
 assert(!first.some(p=>p.includes('..')||p.includes(':')));
 assert(first.includes('local/'));assert(first.includes('angier/'));assert(dailyPaths(inventory,86400000).includes('dunn/'));
 const result=await inspect('synthetic',async(url,opts)=>{
 if(url.endsWith('discovery-sample.json')){assert(!opts.headers);return Response.json(inventory)}
 assert.equal(opts.headers.Authorization,'Bearer synthetic');
 return Response.json({});
 },0);
 assert.equal(result.urls.length,expandedPaths(inventory,0).length);
});
test('transportation sample uses only valid canonical county paths',()=>{const paths=dailyPaths({transportation:['../private','transportation/wake']},0);assert(paths.includes('transportation/'));assert(paths.includes('transportation/wake/'));assert(!paths.some(x=>x.includes('..')));});

test('center and discovery inspection rotates through approved public routes only',()=>{
 const inventory={center:['centers/one','centers/../private','centers/two'],hubs:['centers','/dashboard','radar']};
 assert(dailyPaths(inventory,0).includes('centers/one/'));
 assert(dailyPaths(inventory,86400000).includes('centers/two/'));
 assert(dailyPaths(inventory,86400000).includes('radar/'));
 assert(!dailyPaths(inventory,86400000).some(x=>x.includes('private')||x.includes('dashboard')));
});

test('expanded inspections are bounded and reject unsafe inventory paths',()=>{
 const inventory={town:Array.from({length:100},(_,i)=>'town-'+i),business:Array.from({length:100},(_,i)=>'businesses/item-'+i),project:['project/'+'a'.repeat(32),'../private']};
 const first=expandedPaths(inventory,0);assert(first.length>dailyPaths(inventory,0).length);assert(first.length<=48);assert.equal(first.length,new Set(first).size);assert(!first.some(x=>x.includes('..')));assert.notDeepEqual(first,expandedPaths(inventory,86400000));
});
test('diagnostics distinguish discovery, fetch, canonical, quality and unavailable results',()=>{
 const row={path:'/town/',status:200,verdict:'NEUTRAL'};
 for(const [fields,kind] of [[{coverage:'URL is unknown to Google'},'discovery'],[{coverage:'Crawled - currently not indexed'},'quality'],[{robots:'DISALLOWED'},'blocked'],[{fetch:'NOT_FOUND'},'fetch'],[{google:'https://nextnearby.onrender.com/other/'},'canonical'],[{status:429},'unavailable'],[{verdict:'PASS'},'indexed']])assert.equal(indexingAction({...row,...fields}).kind,kind);
});

test('sitemap inventory uses only same-origin clean canonical routes',()=>{
 const xml='<urlset><url><loc>https://nextnearby.onrender.com/</loc></url><url><loc>https://nextnearby.onrender.com/clayton/</loc></url><url><loc>https://other.example/</loc></url><url><loc>https://nextnearby.onrender.com/private/?token=x</loc></url></urlset>';
 assert.deepEqual(sitemapPaths(xml),['/','/clayton/']);assert.deepEqual(sitemapPaths('<urlset>'),[]);
});
test('inventory rotates uninspected paths first and preserves last good verdict on errors',()=>{
 const paths=['/','/a/','/b/','/c/'];const prior=[{path:'/a/',checked:'2026-12-01',verdict:'PASS',kind:'indexed'},{path:'/removed/',checked:'2026-12-01',verdict:'PASS'}];
 assert.deepEqual(inventoryBatch(paths,prior,3),['','b/','c/']);
 const next=mergeInventory(paths,prior,[{path:'/a/',status:429},{path:'/b/',status:200,verdict:'NEUTRAL',coverage:'URL is unknown to Google'}],'2026-12-02');
 assert.equal(next.length,2);assert.equal(next[0].verdict,'PASS');assert.equal(next[1].kind,'discovery');
});

test('priority inventory interleaves route families instead of alphabetical business-only batches',()=>{
 const paths=['/','/businesses/','/clayton/','/fuquay-varina/','/angier/',...Array.from({length:60},(_,i)=>'/businesses/item-'+i+'/'),'/counties/wake/','/project/abc/','/developments/one/'];
 const result=inventoryBatch(paths,[],24);
 assert.equal(result.length,24);assert.equal(new Set(result).size,24);
 for(const p of ['','businesses/','clayton/','fuquay-varina/','angier/','counties/wake/','project/abc/','developments/one/'])assert(result.includes(p),p);
});

test('inventory history records daily last-known coverage without treating failed refreshes as changes',()=>{
 const base={checked:'2026-12-26T12:00:00Z',inventoryTotal:20,inventory:[{verdict:'PASS'},{verdict:'NEUTRAL'}],urls:[{status:200,verdict:'PASS'}]};
 const first=inventoryHistory(base);assert.deepEqual(first,[{day:'2026-12-26',total:20,checked:2,indexed:1}]);
 assert.deepEqual(inventoryHistory({...base,inventoryStale:true},first),first);
 assert.deepEqual(inventoryHistory({...base,urls:[{status:429}]},first),first);
 assert.equal(inventoryHistory({...base,inventory:[{verdict:'PASS'}]},first).length,1);
 const next=inventoryHistory({...base,checked:'2026-12-27T12:00:00Z'},first);assert.equal(next.length,2);assert.equal(next[0].day,'2026-12-27');
});

test('monitor snapshots and canonical inspection stay isolated by property',async t=>{
 const old=process.env.NN_SUPABASE_URL;process.env.NN_SUPABASE_URL='https://sample.supabase.co';
 t.after(()=>{if(old===undefined)delete process.env.NN_SUPABASE_URL;else process.env.NN_SUPABASE_URL=old});
 const properties=[['https://nextnearby.onrender.com/',1],['sc-domain:explorenextnearby.com',2],['https://explorenextnearby.com/',3]];
 const rows=new Map();
 const request=async(url,o={})=>{
  const u=new URL(url);assert.equal(u.pathname,'/rest/v1/nn_seo_monitor');
  if(o.method==='POST'){const x=JSON.parse(o.body);rows.set(x.id,x);return new Response('')}
  const id=Number(u.searchParams.get('id').slice(3));return Response.json(rows.has(id)?[rows.get(id)]:[]);
 };
 for(const [property,id] of properties){
  const summary={checked:'2026-12-29T12:00:00Z',property};
  await snapshot(request,summary,property);
  assert.equal(rows.get(id).summary.property,property);
  assert.deepEqual(await snapshot(request,undefined,property),summary);
  const origin=id===2?'https://www.explorenextnearby.com/':property;
  const out=await inspect('synthetic',async(url,o={})=>{
   const u=new URL(url);
   if(u.origin===new URL(origin).origin){assert.equal(o.headers,undefined);if(u.pathname==='/sitemap.xml')return new Response('<urlset><url><loc>'+origin+'</loc></url></urlset>');return Response.json({})}
   assert.equal(o.headers.Authorization,'Bearer synthetic');
   if(u.hostname==='searchconsole.googleapis.com'){
    const body=JSON.parse(o.body);assert.equal(body.siteUrl,property);assert.equal(body.inspectionUrl,origin);
    return Response.json({inspectionResult:{indexStatusResult:{verdict:'PASS',googleCanonical:origin}}});
   }
   assert(u.pathname.startsWith('/webmasters/v3/sites/'+encodeURIComponent(property)));
   return Response.json({permissionLevel:'siteOwner',sitemap:[{path:'https://explorenextnearby.com/sitemap.xml'},{path:origin+'sitemap.xml'}]});
  },0,[],property);
  assert.equal(out.sitemap.path,origin+'sitemap.xml');assert.equal(out.urls.length,1);assert.equal(out.urls[0].diagnostic.kind,'indexed');
 }
 assert.equal(rows.size,3);
 let calls=0;const forbidden=()=>{calls++;throw Error('unexpected request')};
 await assert.rejects(snapshot(forbidden,undefined,'https://unapproved.example/'),/unsupported property/);
 await assert.rejects(inspect('synthetic',forbidden,0,[],'https://unapproved.example/'),/unsupported property/);
 assert.equal(calls,0);
});

test('missing sitemap fields stay unavailable and explicit zeros remain measurable',async()=>{
 const {sitemapDetails}=await import('./seo-monitor.mjs');
 const partial=sitemapDetails({contents:[{submitted:'40'},{}]});
 for(const key of ['errors','warnings','pending','reported'])assert.equal(partial[key],null);
 for(const contents of [[],undefined,[{submitted:''}],[{submitted:-1}]])assert.equal(sitemapDetails({contents}).reported,null);
 const known=sitemapDetails({errors:'0',warnings:0,isPending:false,contents:[{submitted:'0'}]});
 assert.equal(known.pending,false);
 for(const key of ['errors','warnings','reported'])assert.equal(known[key],0);
});

test('domain migration preserves prior results without reusing apex verdicts on www',async()=>{
 const {splitHostHistory}=await import('./seo-monitor.mjs');
 const property='sc-domain:explorenextnearby.com';
 const old={sitemap:{path:'https://explorenextnearby.com/sitemap.xml'},inventory:[{path:'/apex/',verdict:'PASS'}]};
 const {prior,previousHost}=splitHostHistory(old,property);
 assert.equal(prior,undefined);
 assert.deepEqual(previousHost.inventory,old.inventory);
 const current={inspectionOrigin:'https://www.explorenextnearby.com/',previousHost};
 assert.deepEqual(splitHostHistory(current,property),{prior:current,previousHost});
 assert.equal(splitHostHistory(old,'https://explorenextnearby.com/').prior,old);
});
