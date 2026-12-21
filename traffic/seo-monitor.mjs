// NN-SEO-10. Fixed property and paths only. Store no query strings, credentials or raw responses.
const base='https://nextnearby.onrender.com/';
const site='https://www.googleapis.com/webmasters/v3/sites/'+encodeURIComponent(base);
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
export async function inspect(access,request,now=Date.now()){
 async function call(url,body){
  try{
   const r=await request(url,{headers:{Authorization:'Bearer '+access,'Content-Type':'application/json'},...(body?{method:'POST',body:JSON.stringify(body)}:{})});
   return r.ok?{status:r.status,value:await r.json()}:{status:r.status};
  }catch{return {status:0}}
 }
 const [prop,feed]=await Promise.all([call(site),call(site+'/sitemaps')]);
 const map=feed.value?.sitemap?.find(m=>m.path===base+'sitemap.xml');
 const summary={propertyStatus:prop.status,permission:safe(prop.value?.permissionLevel),sitemapStatus:feed.status,sitemap:map?{path:base+'sitemap.xml',submitted:safe(map.lastSubmitted),read:safe(map.lastDownloaded),pending:!!map.isPending,errors:Number(map.errors||0),warnings:Number(map.warnings||0),reported:(map.contents||[]).reduce((s,c)=>s+Number(c.submitted||0),0)}:null};
 let inventory;
 try{
  // Never forward a Google bearer token to the public site.
  const response=await request(base+'discovery-sample.json',{method:'GET'});
  if(response.ok)inventory=await response.json();
 }catch{}
 const paths=dailyPaths(inventory,now);
 summary.expanded=paths.length>=11;
 summary.urls=await Promise.all(paths.map(async path=>{
 const url=base+path,r=await call('https://searchconsole.googleapis.com/v1/urlInspection/index:inspect',{inspectionUrl:url,siteUrl:base,languageCode:'en-US'});
 const x=r.value?.inspectionResult?.indexStatusResult||{};
 return {path:'/'+path,status:r.status,verdict:safe(x.verdict),coverage:safe(x.coverageState),crawl:safe(x.lastCrawlTime),fetch:safe(x.pageFetchState),robots:safe(x.robotsTxtState),indexing:safe(x.indexingState),google:canonical(x.googleCanonical),declared:canonical(x.userCanonical)};
 }));
 return summary;
}
export async function snapshot(request,summary){
 const url=process.env.NN_SUPABASE_URL.replace(/\/$/,'')+'/rest/v1/nn_seo_monitor';
 const headers={apikey:process.env.NN_SUPABASE_SECRET,'Content-Type':'application/json',Prefer:'resolution=merge-duplicates,return=minimal'};
 const r=await request(url+(summary?'?on_conflict=id':'?id=eq.1&select=summary'),{headers,method:summary?'POST':'GET',...(summary?{body:JSON.stringify({id:1,checked_at:summary.checked,summary})}:{})});
 if(!r.ok)throw Error('monitor storage');
 if(!summary)return (await r.json())[0]?.summary;
}
export async function monitor(access,request,performance){
 const prior=await snapshot(request).catch(()=>null);
 if(prior?.version===10&&prior?.urls&&Date.now()-Date.parse(prior.checked)<pause)return prior;
 const summary={version:10,checked:new Date().toISOString(),...await inspect(access,request),performance};
 const previous=new Map((prior?.urls||[]).map(x=>[x.path,x]));
 for(const x of summary.urls){
  const prev=previous.get(x.path);
  if(prev?.verdict&&x.verdict&&prev.verdict!==x.verdict)x.previous=prev.verdict;
 }
 const days=Array.isArray(prior?.history)?prior.history:[];
 const day=summary.checked.slice(0,10);
 summary.history=[{day,checked:summary.urls.length,indexed:summary.urls.filter(x=>x.verdict==='PASS').length,unavailable:summary.urls.filter(x=>!x.verdict).length},...days.filter(x=>x.day!==day)].slice(0,14);
 try{await snapshot(request,summary)}catch{summary.unsaved=true}
 return summary;
}
