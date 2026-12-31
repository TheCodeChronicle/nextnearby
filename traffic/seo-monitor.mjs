// NN-SEO-10. Fixed property and paths only. Store no query strings, credentials or raw responses.
import {lostPages} from './seo-insights.mjs';
const base='https://nextnearby.onrender.com/';
const config=p=>{if(![base,'sc-domain:explorenextnearby.com','https://explorenextnearby.com/'].includes(p))throw Error('unsupported property');return {base:p.startsWith('sc-domain:')?'https://www.explorenextnearby.com/':p,id:p===base?1:p.startsWith('sc-domain:')?2:3}};
const pause=6*3600000;
const safe=(s,n=120)=>typeof s==='string'?s.slice(0,n):null;
const canonical=s=>{try{const u=new URL(s);return u.origin+u.pathname.slice(0,180)}catch{return null}};
export function windowPT(now=Date.now()){
 const end=new Intl.DateTimeFormat('sv-SE',{timeZone:'America/Los_Angeles'}).format(new Date(now));
 return {start:new Date(Date.parse(end)-179*86400000).toISOString().slice(0,10),end};
}
export function dailyPaths(inventory,now){
 const day=Math.floor(now/86400000);
 const paths=new Set(['','businesses/','clayton/','businesses/dunkin--clayton/','businesses/dunkin--clayton-2627/']);
 const shapes={town:/^[a-z0-9-]+$/,county:/^counties\/[a-z-]+$/,business:/^businesses\/[a-z0-9-]+$/,development:/^developments\/[a-z0-9-]+$/,project:/^project\/[a-f0-9]{32}$/};
 for(const [kind,re] of Object.entries(shapes)){
  const entries=inventory?.[kind];
  if(!Array.isArray(entries))continue;
  const choices=entries.filter(x=>typeof x==='string'&&x.length<=150&&re.test(x)&&!paths.has(x+'/'));
  if(choices.length)paths.add(choices[day%choices.length]+'/');
 }
 if(paths.size===5)paths.add(['angier/','dunn/','lillington/','sanford/'][day%4]);
 if(paths.size===10)paths.add('local/');
 const transport=Array.isArray(inventory?.transportation)?inventory.transportation.filter(x=>typeof x==='string'&&/^transportation\/[a-z-]+$/.test(x)):[];
 if(transport.length){paths.add('transportation/');paths.add(transport[day%transport.length]+'/');}
 const centers=Array.isArray(inventory?.center)?inventory.center.filter(x=>typeof x==='string'&&/^centers\/[a-z0-9-]{1,140}$/.test(x)):[];
 if(centers.length)paths.add(centers[day%centers.length]+'/');
 const hubs=Array.isArray(inventory?.hubs)?inventory.hubs.filter(x=>['centers','radar','business-discovery','opening-calendar'].includes(x)):[];
 if(hubs.length)paths.add(hubs[day%hubs.length]+'/');
 return [...paths];
}
// Keep the legacy sample selector for compatibility; expand using bounded, validated paths.
export function expandedPaths(inventory,now){
 const paths=new Set(dailyPaths(inventory,now)),day=Math.floor(now/86400000);
 const groups={town:[/^[a-z0-9-]+$/,5],county:[/^counties\/[a-z-]+$/,4],business:[/^businesses\/[a-z0-9-]+$/,6],development:[/^developments\/[a-z0-9-]+$/,5],project:[/^project\/[a-f0-9]{32}$/,6],center:[/^centers\/[a-z0-9-]+$/,3],transportation:[/^transportation\/[a-z-]+$/,3]};
 if(!inventory||typeof inventory!=='object')return [...paths];
 for(const [kind,[shape,count]] of Object.entries(groups)){
  const source=Array.isArray(inventory[kind])?inventory[kind]:[];
  const choices=[...new Set(source.filter(x=>typeof x==='string'&&x.length<=150&&shape.test(x)))].sort();
  if(!choices.length)continue;
  const start=((day*count)%choices.length+choices.length)%choices.length;
  for(let i=0;i<Math.min(count,choices.length);i++)paths.add(choices[(start+i)%choices.length]+'/');
 }
 return [...paths].slice(0,48);
}
export function indexingAction(x,origin=base){
 if(x.status!==200||!x.verdict)return {kind:'unavailable',action:'Retry inspection; check API quota or access. No indexing verdict is available.'};
 if(x.robots==='DISALLOWED'||x.indexing?.startsWith('BLOCKED'))return {kind:'blocked',action:'Review robots.txt, HTTP headers and meta robots. Remove unintended restrictions only.'};
 if(x.fetch&&x.fetch!=='SUCCESSFUL'&&!x.fetch.includes('UNSPECIFIED'))return {kind:'fetch',action:'Check the live URL response, redirects and server errors before requesting indexing.'};
 if((x.google&&x.google!==origin+x.path.slice(1))||(x.declared&&x.declared!==origin+x.path.slice(1)))return {kind:'canonical',action:'Compare declared and Google-selected canonicals; align sitemap and internal links.'};
 if(x.verdict==='PASS')return {kind:'indexed',action:'Keep the page accessible and its source-linked content current.'};
 if(/unknown to google|discovered.*not indexed/i.test(x.coverage||''))return {kind:'discovery',action:'Verify the URL is in the production sitemap and linked from relevant hubs; request indexing in Search Console for priority pages.'};
 if(/crawled.*not indexed/i.test(x.coverage||''))return {kind:'quality',action:'Review distinct useful content, duplication and internal links; indexing is not guaranteed.'};
 return {kind:'review',action:'Open URL Inspection in Search Console and review the specific coverage reason.'};
}
export function sitemapPaths(xml,origin=base){
 if(typeof xml!=='string'||xml.length>2000000||!/<urlset\b/.test(xml)||!/<\/urlset>/.test(xml))return [];
 const paths=new Set();
 for(const [,raw] of xml.matchAll(/<loc>\s*([^<]+)\s*<\/loc>/g)){
  try{const u=new URL(raw.trim());if(u.origin===new URL(origin).origin&&!u.search&&!u.hash&&!u.username&&!u.password&&/^\/(?:[a-z0-9-]+\/)*$/.test(u.pathname)&&u.pathname.length<=180)paths.add(u.pathname)}catch{}
 }
 return [...paths].sort().slice(0,5000);
}
export function inventoryBatch(paths,prior,limit=48){
 const known=new Map((Array.isArray(prior)?prior:[]).map(x=>[x.path,x]));
 const priority=['/','/businesses/','/clayton/','/fuquay-varina/','/angier/','/local/','/business-discovery/','/opening-calendar/','/projects/','/apex/','/holly-springs/','/dunn/','/lillington/','/sanford/'];
 const available=[...new Set(paths)];
 const eligible=priority.filter(p=>available.includes(p));
 const selected=[];
 const add=p=>{if(selected.length<limit&&!selected.includes(p))selected.push(p)};
 // Recheck at most four priority URLs each batch, oldest first.
 const revisit=eligible.filter(p=>known.has(p)).sort((a,b)=>(known.get(a)?.checked||'').localeCompare(known.get(b)?.checked||'')||priority.indexOf(a)-priority.indexOf(b));
 for(const p of revisit.slice(0,Math.min(4,Math.floor(limit/8))))add(p);
 for(const p of eligible.filter(p=>!known.has(p)).slice(0,Math.min(8,Math.floor(limit/3))))add(p);
 const group=p=>p.split('/').filter(Boolean).length===1?'hubs':p.split('/')[1];
 function fill(candidates){
  const queues=new Map();
  for(const p of candidates){
   const k=group(p);
   if(!queues.has(k))queues.set(k,[]);
   queues.get(k).push(p);
  }
  while(selected.length<limit&&queues.size){
   for(const [k,q] of queues){
    if(selected.length>=limit)break;
    add(q.shift());
    if(!q.length)queues.delete(k);
   }
  }
 }
 // Finish uninspected inventory before spending remaining slots on repeat checks.
 fill(available.filter(p=>!known.has(p)&&!selected.includes(p)).sort());
 fill(available.filter(p=>known.has(p)&&!selected.includes(p)).sort((a,b)=>(known.get(a)?.checked||'').localeCompare(known.get(b)?.checked||'')||a.localeCompare(b)));
 return selected.map(p=>p.slice(1));
}
export function mergeInventory(paths,prior,rows,checked,origin=base){
 const valid=new Set(paths),entries=new Map();
 for(const x of Array.isArray(prior)?prior:[])if(valid.has(x.path)&&x.checked&&x.verdict)entries.set(x.path,x);
 for(const x of rows)if(valid.has(x.path)&&x.status===200&&x.verdict)entries.set(x.path,{path:x.path,checked,verdict:x.verdict,kind:indexingAction(x,origin).kind});
 return [...entries.values()].sort((a,b)=>a.path.localeCompare(b.path));
}
// Search Console can omit fields while processing a submitted sitemap.
function count(value){
 if(typeof value==='string'&&/^\d+$/.test(value))value=Number(value);
 return Number.isSafeInteger(value)&&value>=0?value:null;
}
export function sitemapDetails(map){
 const totals=Array.isArray(map.contents)?map.contents.map(x=>count(x?.submitted)):[];
 return {path:map.path,submitted:safe(map.lastSubmitted),read:safe(map.lastDownloaded),
  pending:typeof map.isPending==='boolean'?map.isPending:null,
  errors:count(map.errors),warnings:count(map.warnings),
  reported:totals.length&&totals.every(x=>x!==null)?count(totals.reduce((a,b)=>a+b,0)):null};
}
export async function inspect(access,request,now=Date.now(),prior=[],property=base){
 const {base:origin}=config(property),site='https://www.googleapis.com/webmasters/v3/sites/'+encodeURIComponent(property);
 async function call(url,body){
  try{
   const r=await request(url,{headers:{Authorization:'Bearer '+access,'Content-Type':'application/json'},...(body?{method:'POST',body:JSON.stringify(body)}:{})});
   return r.ok?{status:r.status,value:await r.json()}:{status:r.status};
  }catch{return {status:0}}
 }
 const [prop,feed]=await Promise.all([call(site),call(site+'/sitemaps')]);
 const map=feed.value?.sitemap?.find(m=>m.path===origin+'sitemap.xml');
 const summary={propertyStatus:prop.status,permission:safe(prop.value?.permissionLevel),sitemapStatus:feed.status,sitemap:map?sitemapDetails(map):null,inspectionOrigin:origin};
 let inventory;
 try{
  // Never forward a Google bearer token to the public site.
  const response=await request(origin+'discovery-sample.json',{method:'GET'});
  if(response.ok)inventory=await response.json();
 }catch{}
 let sitemap=[];
 try{
  const r=await request(origin+'sitemap.xml',{method:'GET',redirect:'error'});
  if(r.ok)sitemap=sitemapPaths(await r.text(),origin);
 }catch{}
 const paths=sitemap.length?inventoryBatch(sitemap,prior):expandedPaths(inventory,now);
 summary.expanded=paths.length>=11;
 summary.urls=[];
 for(let offset=0;offset<paths.length;offset+=4){
 const batch=await Promise.all(paths.slice(offset,offset+4).map(async path=>{
 const url=origin+path,r=await call('https://searchconsole.googleapis.com/v1/urlInspection/index:inspect',{inspectionUrl:url,siteUrl:property,languageCode:'en-US'});
 const x=r.value?.inspectionResult?.indexStatusResult||{};
 return {path:'/'+path,status:r.status,verdict:safe(x.verdict),coverage:safe(x.coverageState),crawl:safe(x.lastCrawlTime),fetch:safe(x.pageFetchState),robots:safe(x.robotsTxtState),indexing:safe(x.indexingState),google:canonical(x.googleCanonical),declared:canonical(x.userCanonical)};
 }));
 summary.urls.push(...batch.map(x=>({...x,diagnostic:indexingAction(x,origin)})));
 if(batch.some(x=>x.status===429))break;
 }
 summary.planned=paths.length;
 if(sitemap.length){
  summary.inventory=mergeInventory(sitemap,prior,summary.urls,new Date(now).toISOString(),origin);
  summary.inventoryTotal=sitemap.length;
 }else if(Array.isArray(prior)&&prior.length){
  summary.inventory=prior;summary.inventoryStale=true;
 }
 return summary;
}
export async function snapshot(request,summary,property=base){
 const {id}=config(property);
 const url=process.env.NN_SUPABASE_URL.replace(/\/$/,'')+'/rest/v1/nn_seo_monitor';
 const headers={apikey:process.env.NN_SUPABASE_SECRET,'Content-Type':'application/json',Prefer:'resolution=merge-duplicates,return=minimal'};
 const r=await request(url+(summary?'?on_conflict=id':'?id=eq.'+id+'&select=summary'),{headers,method:summary?'POST':'GET',...(summary?{body:JSON.stringify({id,checked_at:summary.checked,summary})}:{})});
 if(!r.ok){console.warn('NN_SEO snapshot storage '+(summary?'write':'read')+' HTTP '+r.status);throw Error('monitor storage')}
 if(!summary)return (await r.json())[0]?.summary;
}
// Historical last-known inventory, not a live or sitewide Google index count.
export function inventoryHistory(summary,prior=[]){
 const previous=Array.isArray(prior)?prior.filter(x=>x&&/^\d{4}-\d{2}-\d{2}$/.test(x.day)&&Number.isInteger(x.total)&&Number.isInteger(x.checked)&&Number.isInteger(x.indexed)&&x.total>0&&x.indexed>=0&&x.indexed<=x.checked&&x.checked<=x.total):[];
 if(summary.inventoryStale||!Array.isArray(summary.inventory)||!Number.isInteger(summary.inventoryTotal)||summary.inventoryTotal<=0||summary.inventory.length>summary.inventoryTotal||!summary.urls?.some(x=>x.status===200&&x.verdict))return previous.slice(0,90);
 const day=summary.checked.slice(0,10);
 const row={day,total:summary.inventoryTotal,checked:summary.inventory.length,indexed:summary.inventory.filter(x=>x.verdict==='PASS').length};
 return [row,...previous.filter(x=>x.day!==day)].sort((a,b)=>b.day.localeCompare(a.day)).slice(0,90);
}
// Path-only inspection results belong to one host. Preserve the earlier
// inventory separately so a migration cannot generate false lost-page alerts.
export function splitHostHistory(saved,property){
 if(!saved||property!=='sc-domain:explorenextnearby.com')return {prior:saved};
 const current=config(property).base;
 if(saved.inspectionOrigin===current||(!saved.inspectionOrigin&&saved.sitemap?.path===current+'sitemap.xml'))
  return {prior:saved,previousHost:saved.previousHost};
 const {checked,sitemap,urls,inventory,inventoryTotal,history,inventoryHistory,lost}=saved;
 return {previousHost:{checked,sitemap,urls,inventory,inventoryTotal,history,inventoryHistory,lost}};
}
export async function monitor(access,request,performance,property=base){
 // Never replace durable inspection history when the previous snapshot cannot be read.
 const savedReport=await snapshot(request,undefined,property);
 const {prior,previousHost}=splitHostHistory(savedReport,property);
 if(prior?.version===14&&prior?.urls&&Date.now()-Date.parse(prior.checked)<pause)return prior;
 const summary={version:14,checked:new Date().toISOString(),...await inspect(access,request,Date.now(),prior?.inventory||[],property),performance};
 if(previousHost)summary.previousHost=previousHost;
 if(summary.inventoryStale)summary.inventoryTotal=prior?.inventoryTotal;
 const previous=new Map((prior?.urls||[]).map(x=>[x.path,x]));
 for(const x of summary.urls){
  const prev=previous.get(x.path);
  if(prev?.verdict&&x.verdict&&prev.verdict!==x.verdict)x.previous=prev.verdict;
 }
 summary.lost=lostPages(prior,summary.urls,summary.checked);
 const days=Array.isArray(prior?.history)?prior.history:[];
 const day=summary.checked.slice(0,10);
 summary.history=[{day,checked:summary.urls.length,indexed:summary.urls.filter(x=>x.verdict==='PASS').length,unavailable:summary.urls.filter(x=>!x.verdict).length},...days.filter(x=>x.day!==day)].slice(0,14);
 summary.inventoryHistory=inventoryHistory(summary,prior?.inventoryHistory);
 if(!summary.urls?.some(x=>x.status===200&&x.verdict)){console.warn('NN_SEO no successful inspections; preserving durable history');return {...summary,unsaved:true}}
 try{await snapshot(request,summary,property);const saved=await snapshot(request,undefined,property);if(saved?.checked!==summary.checked)throw Error('monitor verification')}catch{console.warn('NN_SEO snapshot not verified');summary.unsaved=true}
 return summary;
}
