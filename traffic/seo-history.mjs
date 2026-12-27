// NN-SEO-24. One row per Google reporting day (Pacific), so periods can be added without overlap.
// Stores bounded aggregate query/page rows only; no visitor identifiers.
const property=encodeURIComponent('https://nextnearby.onrender.com/');
const endpoint='https://www.googleapis.com/webmasters/v3/sites/'+property+'/searchAnalytics/query';
export const RETAIN_DAYS=180,BACKFILL_DAYS=90,PER_RUN=5,TOP_ROWS=50,SETTLE_DAYS=3;
export function daysBefore(now,n){
 const today=new Intl.DateTimeFormat('sv-SE',{timeZone:'America/Los_Angeles'}).format(new Date(now));
 return new Date(Date.parse(today)-n*86400000).toISOString().slice(0,10);
}
// Newest first. Recent days are skipped until Google's figures have settled.
export function missingDays(stored,now,limit=PER_RUN){
 const have=new Set(stored),out=[];
 for(let n=SETTLE_DAYS;n<=BACKFILL_DAYS&&out.length<limit;n++){const d=daysBefore(now,n);if(!have.has(d))out.push(d)}
 return out;
}
export function compact(rows){
 return (Array.isArray(rows)?rows:[]).map(x=>({name:String(x.keys?.[0]??'').slice(0,512),clicks:Number(x.clicks),impressions:Number(x.impressions),position:Number(x.position)}))
  .filter(x=>x.name&&Number.isFinite(x.clicks)&&Number.isFinite(x.impressions)&&Number.isFinite(x.position)&&x.clicks>=0&&x.impressions>=x.clicks&&x.position>=0)
  .sort((a,b)=>b.impressions-a.impressions).slice(0,TOP_ROWS);
}
export async function collectHistory(access,request,now=Date.now(),env=process.env){
 const table=env.NN_SUPABASE_URL.replace(/\/$/,'')+'/rest/v1/nn_seo_daily';
 const headers={apikey:env.NN_SUPABASE_SECRET,'Content-Type':'application/json'};
 const list=await request(table+'?select=day&order=day.desc&limit='+RETAIN_DAYS,{headers});
 // Missing table or storage outage: spend no Google quota.
 if(!list.ok)return {status:'storage_unavailable',saved:0};
 const stored=(await list.json()).map(x=>x.day);
 let saved=0,failed=0;
 for(const day of missingDays(stored,now)){
  try{
   const [queries,pages]=await Promise.all(['query','page'].map(async dimension=>{
    const r=await request(endpoint,{method:'POST',headers:{Authorization:'Bearer '+access,'Content-Type':'application/json'},body:JSON.stringify({startDate:day,endDate:day,dimensions:[dimension],rowLimit:250,type:'web',dataState:'final'})});
    if(!r.ok)throw Error('google');
    return compact((await r.json()).rows);
   }));
   // An entirely empty response may mean the day is not final yet; leave it for a later run.
   if(!queries.length&&!pages.length)continue;
   // ignore-duplicates: a stored day is never overwritten.
   const w=await request(table+'?on_conflict=day',{method:'POST',headers:{...headers,Prefer:'resolution=ignore-duplicates,return=minimal'},body:JSON.stringify({day,queries,pages})});
   if(!w.ok)throw Error('storage');
   const check=await request(table+'?select=day&day=eq.'+day,{headers});
   if(!check.ok||(await check.json())[0]?.day!==day)throw Error('verification');
   saved++;
  }catch{failed++}
 }
 await request(table+'?day=lt.'+daysBefore(now,RETAIN_DAYS),{method:'DELETE',headers}).catch(()=>{});
 return {status:failed?'partial':'ok',saved,failed,stored:stored.length+saved};
}
