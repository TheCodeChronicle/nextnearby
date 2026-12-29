import {hosting} from '../hosting-config.mjs';
import {performanceStore,summarizePerformance,incidentChanges} from './performance-store.mjs';
// Fixed public URLs only; no owner credentials or visitor identifiers.
const origin=hosting().publicOrigin;
const routes=['/','/robots.txt','/sitemap.xml','/clayton/','/fuquay-varina/','/businesses/','/local/'];
export async function probeSite(request=fetch,now=Date.now){
 const checked=new Date(now()).toISOString();
 const pages=await Promise.all(routes.map(async path=>{
  const start=now();
  try{
   const r=await request(origin+path,{redirect:'manual',signal:AbortSignal.timeout(8000)});
   const responseMs=Math.max(0,now()-start);
   const type=r.headers.get('content-type')||'';
   const contentLength=r.headers.get('content-length');
   const bytes=contentLength!==null&&/^\d+$/.test(contentLength)?Number(contentLength):null;
   const row={path,status:r.status,responseMs,bytes,type:type.slice(0,100)};
   if(r.ok&&(path==='/robots.txt'||path==='/sitemap.xml')){
    const body=await r.text();
    row.valid=path==='/robots.txt'?body.split(/\r?\n/).some(line=>line.trim().toLowerCase()==='sitemap: '+origin+'/sitemap.xml'):/<urlset\b/.test(body)&&/<\/urlset>/.test(body);
   }else if(r.body)await r.body.cancel();
   return row;
  }catch{return {path,status:0,responseMs:Math.max(0,now()-start),error:'Request unavailable'}}
 }));
 return {checked,pages,scope:'Server-side response-header timing, not browser load time or Core Web Vitals.'};
}
// Bounded process-local history, fixed public paths only.
export function regressions(current,history){
 const alerts=[];
 for(const p of current.pages){
  const earlier=history.map(h=>h.pages.find(x=>x.path===p.path)).filter(Boolean).slice(0,5);
  const last=earlier[0];
  const good=earlier.filter(x=>x.status===200&&x.valid!==false).map(x=>x.responseMs).sort((a,b)=>a-b);
  const baseline=good.length>=3?good[Math.floor(good.length/2)]:null;
  if(p.status!==200||p.valid===false){
   const repeated=last&&(last.status!==200||last.valid===false);
   alerts.push({path:p.path,kind:'availability',severity:repeated?'critical':'warning',message:p.valid===false?'Expected sitemap or robots content missing':p.status?'Unexpected HTTP '+p.status:'Request unavailable'});
  }else if(p.responseMs>2000&&last?.status===200&&last.responseMs>2000){
   alerts.push({path:p.path,kind:'slow',severity:'warning',message:'Response exceeded two seconds in consecutive checks'});
  }else if(baseline!==null&&p.responseMs>1000&&p.responseMs>=baseline*2&&p.responseMs-baseline>=500){
   alerts.push({path:p.path,kind:'regression',severity:'warning',message:'Response time increased substantially over recent successful checks'});
  }
 }
 return alerts;
}
let cache=null,pending=null,history=[],lastPrune=0;
const historyLimit=48;
export async function liveHealth(){
 if(cache&&Date.now()-cache.at<300000)return cache.value;
 if(pending)return pending;
 pending=probeSite().then(async value=>{
  const now=Date.now();let durable=false,prior=history,store;
  try{store=performanceStore();const saved=await store.read(now);prior=[...new Map([...saved,...history].map(h=>[Date.parse(h.checked),h])).values()].sort((a,b)=>Date.parse(b.checked)-Date.parse(a.checked));await store.append(value);durable=true;}catch{console.warn('NN_SEO_PERFORMANCE storage unavailable');}
  const alerts=regressions(value,prior),incidents=incidentChanges(value,prior[0]);
  const priorAlerts=prior.length>1?regressions(prior[0],prior.slice(1)):[];
  const changed=alerts.filter(a=>!priorAlerts.some(b=>b.path===a.path&&b.kind===a.kind&&b.severity===a.severity));
  const full=[{checked:value.checked,pages:value.pages},...prior];
  history=full.slice(0,historyLimit);
  if(durable&&now-lastPrune>86400000){try{await store.prune(now);lastPrune=now;}catch{console.warn('NN_SEO_PERFORMANCE retention cleanup unavailable');}}
  const daily=summarizePerformance(full,now);
  const report={...value,alerts,incidents,daily,durable,history:history.map(h=>({checked:h.checked,available:h.pages.filter(p=>p.status===200&&p.valid!==false).length,slow:h.pages.filter(p=>p.status===200&&p.responseMs>2000).length})),historyScope:durable?'Database-backed rolling 30-day sampled history. Missing checks are not uptime.':'Storage unavailable; showing temporary process history only.'};
  cache={at:Date.now(),value:report};
  if(changed.length||incidents.length)console.warn('NN_SEO_PERFORMANCE '+JSON.stringify({checked:value.checked,alerts:changed,incidents}));
  return report;
 }).finally(()=>{pending=null});
 return pending;
}
