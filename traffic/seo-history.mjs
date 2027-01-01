// NN-SEO-24. One row per Google reporting day (Pacific), so periods can be added without overlap.
// Stores bounded aggregate query/page rows only; no visitor identifiers.
const legacy='https://nextnearby.onrender.com/';
const supported=new Set([legacy,'sc-domain:explorenextnearby.com','https://explorenextnearby.com/']);
function storage(property){
 if(!supported.has(property))throw Error('unsupported property');
 return property===legacy?'nn_seo_daily':property.startsWith('sc-domain:')?'nn_seo_daily_domain':'nn_seo_daily_prefix';
}
export const RETAIN_DAYS=180,BACKFILL_DAYS=90,PER_RUN=5,TOP_ROWS=50,SETTLE_DAYS=3,EMPTY_FINAL_DAYS=10,MAX_ATTEMPTS=10;
export function daysBefore(now,n){
 const today=new Intl.DateTimeFormat('sv-SE',{timeZone:'America/Los_Angeles'}).format(new Date(now));
 return new Date(Date.parse(today)-n*86400000).toISOString().slice(0,10);
}
// Newest first. Recent days are skipped until Google's figures have settled.
export function missingDays(stored,now,limit=PER_RUN){
 const have=new Set(stored),out=[];
 for(let n=SETTLE_DAYS;n<SETTLE_DAYS+BACKFILL_DAYS&&out.length<limit;n++){const d=daysBefore(now,n);if(!have.has(d))out.push(d)}
 return out;
}
export function compact(rows){
 return (Array.isArray(rows)?rows:[]).map(x=>({name:String(x.keys?.[0]??'').slice(0,512),clicks:Number(x.clicks??NaN),impressions:Number(x.impressions??NaN),position:Number(x.position??NaN)}))
  .filter(x=>x.name&&Number.isFinite(x.clicks)&&Number.isFinite(x.impressions)&&Number.isFinite(x.position)&&x.clicks>=0&&x.impressions>=x.clicks&&x.position>=0)
  .sort((a,b)=>b.impressions-a.impressions).slice(0,TOP_ROWS);
}
export async function collectHistory(access,request,now=Date.now(),env=process.env,property=legacy){
 const table=env.NN_SUPABASE_URL.replace(/\/$/,'')+'/rest/v1/'+storage(property);
 const endpoint='https://www.googleapis.com/webmasters/v3/sites/'+encodeURIComponent(property)+'/searchAnalytics/query';
 const headers={apikey:env.NN_SUPABASE_SECRET,'Content-Type':'application/json'};
 const list=await request(table+'?select=day&order=day.desc&limit='+RETAIN_DAYS,{headers});
 // Missing table or storage outage: spend no Google quota.
 if(!list.ok)return report({status:'storage_unavailable',reason:'storage read HTTP '+list.status,saved:0});
 const stored=(await list.json()).map(x=>x.day);
 let saved=0,failed=0,attempts=0,reason=null,finalDates;
 // Cross-check recent gaps against a separate, finalized date series.
 // Keep a gap pending unless Google returned a later reporting day.
 async function finalDetailCheck(day){
  if(!stored.some(d=>d>day))return false;
  if(!finalDates){
   const r=await request(endpoint,{method:'POST',headers:{Authorization:'Bearer '+access,'Content-Type':'application/json'},
    body:JSON.stringify({startDate:daysBefore(now,EMPTY_FINAL_DAYS),endDate:daysBefore(now,SETTLE_DAYS),dimensions:['date'],dataState:'final',type:'web',rowLimit:100})});
   if(!r.ok)throw Error('Google HTTP '+r.status);
   const data=await r.json();
   if(!Array.isArray(data.rows)||!data.rows.every(x=>/^\d{4}-\d{2}-\d{2}$/.test(x?.keys?.[0])))return false;
   finalDates=data.rows.map(x=>x.keys[0]);
  }
  // A date-level property total can exist without any reportable queries or pages.
  // Persist only the actual empty dimension arrays, never an inferred total.
  return finalDates.some(d=>d>day&&d<=daysBefore(now,SETTLE_DAYS));
 }
 for(const day of missingDays(stored,now,BACKFILL_DAYS)){
  // A recent day with no figures yet must not stop older days being collected.
  if(saved>=PER_RUN||attempts>=MAX_ATTEMPTS||failed>=2)break;
  attempts++;
  try{
   const [queries,pages]=await Promise.all(['query','page'].map(async dimension=>{
    const r=await request(endpoint,{method:'POST',headers:{Authorization:'Bearer '+access,'Content-Type':'application/json'},body:JSON.stringify({startDate:day,endDate:day,dimensions:[dimension],rowLimit:250,type:'web',dataState:'final'})});
    if(!r.ok)throw Error('Google HTTP '+r.status);
    const payload=await r.json();
    if(!payload||typeof payload!=='object'||Array.isArray(payload)||('rows' in payload&&!Array.isArray(payload.rows)))throw Error('Invalid Google response');
    const rows=compact(payload.rows);
    if(payload.rows?.length&&!rows.length)throw Error('Invalid Google rows');
    return rows;
   }));
   // Recent empty days may not be final yet. Older ones are recorded as having no reported rows.
   if(!queries.length&&!pages.length&&day>daysBefore(now,EMPTY_FINAL_DAYS)&&!await finalDetailCheck(day))continue;
   // ignore-duplicates: a stored day is never overwritten.
   const w=await request(table+'?on_conflict=day',{method:'POST',headers:{...headers,Prefer:'resolution=ignore-duplicates,return=minimal'},body:JSON.stringify({day,queries,pages})});
   if(!w.ok)throw Error('storage write HTTP '+w.status);
   const check=await request(table+'?select=day&day=eq.'+day,{headers});
   if(!check.ok||(await check.json())[0]?.day!==day)throw Error('saved row could not be read back');
   saved++;
  }catch(e){failed++;reason=/^(Google HTTP|storage write HTTP|saved row)/.test(e.message)?e.message:'request failed'}
 }
 await request(table+'?day=lt.'+daysBefore(now,RETAIN_DAYS),{method:'DELETE',headers}).catch(()=>{});
 return report({status:failed?'partial':'ok',reason,saved,failed,stored:stored.length+saved});
}
// Status codes and counts only: never tokens, queries or response bodies.
function report(result){console.warn('NN_SEO_HISTORY '+JSON.stringify(result));return result}
export async function readHistory(request,env=process.env,property=legacy){
 const url=env.NN_SUPABASE_URL.replace(/\/$/,'')+'/rest/v1/'+storage(property)+'?select=day,collected_at,queries,pages&order=day.desc&limit='+RETAIN_DAYS;
 const r=await request(url,{headers:{apikey:env.NN_SUPABASE_SECRET}});
 if(!r.ok)throw Error('storage');
 return r.json();
}
