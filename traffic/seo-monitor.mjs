// NN-SEO-07. Fixed property and paths only. Store no query strings, credentials or raw responses.
const base='https://nextnearby.onrender.com/';
const site='https://www.googleapis.com/webmasters/v3/sites/'+encodeURIComponent(base);
const pause=6*3600000;
const safe=(s,n=120)=>typeof s==='string'?s.slice(0,n):null;
const canonical=s=>{try{const u=new URL(s);return u.origin+u.pathname.slice(0,180)}catch{return null}};
export function windowPT(now=Date.now()){
 const end=new Intl.DateTimeFormat('sv-SE',{timeZone:'America/Los_Angeles'}).format(new Date(now));
 return {start:new Date(Date.parse(end)-179*86400000).toISOString().slice(0,10),end};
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
 const towns=['angier','dunn','lillington','apex','raleigh','cary','fuquay-varina','sanford'];
 const paths=['','businesses/','clayton/','businesses/dunkin--clayton/','businesses/dunkin--clayton-2627/',towns[Math.floor(now/86400000)%towns.length]+'/'];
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
 if(prior?.urls&&Date.now()-Date.parse(prior.checked)<pause)return prior;
 const summary={checked:new Date().toISOString(),...await inspect(access,request),performance};
 try{await snapshot(request,summary)}catch{summary.unsaved=true}
 return summary;
}
