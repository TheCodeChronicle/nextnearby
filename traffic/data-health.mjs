import {readFileSync} from 'node:fs';
const review=JSON.parse(readFileSync(new URL('./municipal-review.json',import.meta.url),'utf8'));
let releaseLedger='';
try{releaseLedger=readFileSync(new URL('./BUILD-LEDGER.md',import.meta.url),'utf8')}catch{console.warn('Build ledger unavailable')}
import {qualityReview} from './quality-review.mjs';
// Published-snapshot indicators: not a census or a guarantee of accuracy.
export function townQuality(projects,sources,mapRecords,asOf){
 const ratio=(n,d)=>d?Math.round(100*n/d):null;
 const validLink=v=>{try{const u=new URL(v);return ['http:','https:'].includes(u.protocol)&&!u.username&&!u.password}catch{return false}};
 const known=sources.every(s=>['available','source_error'].includes(s.status));
 const dates=sources.map(s=>Date.parse(s.last_success)).filter(Number.isFinite);
 const days=dates.length?Math.floor((Date.parse(asOf)-Math.max(...dates))/86400000):null;
 const mapped=Array.isArray(mapRecords)?new Set(mapRecords.filter(r=>typeof r.id==='string'&&Array.isArray(r.coordinates)&&r.coordinates.length===2&&r.coordinates.every(Number.isFinite)&&Math.abs(r.coordinates[0])<=90&&Math.abs(r.coordinates[1])<=180).map(r=>r.id)):null;
 const n=projects.length;
 const indicators={
  source_health:known?ratio(sources.filter(s=>s.status==='available').length,sources.length):null,
  freshness:days===null||days<0?null:days<=7?100:days<=30?75:days<=90?40:0,
  source_links:ratio(projects.filter(p=>validLink(p.record_source)).length,n),
  timeline_consistency:ratio(projects.filter(p=>!p.date_conflict).length,n),
  category_representation:n?ratio(['business','homes','other'].filter(g=>projects.some(p=>p.group===g)).length,3):null,
  map_coverage:mapped?ratio(projects.filter(p=>typeof p.id==='string'&&mapped.has(p.id)).length,n):null
 };
 const weights={source_health:25,freshness:20,source_links:20,timeline_consistency:15,category_representation:10,map_coverage:10};
 const measured_weight=Object.keys(weights).reduce((sum,k)=>sum+(indicators[k]===null?0:weights[k]),0);
 const score=measured_weight===100?Math.round(Object.keys(weights).reduce((sum,k)=>sum+weights[k]*indicators[k],0)/100):null;
 return {score,measured_weight,indicators};
}
// Aggregate only published datasets. Never interpret missing records as no development.
export function dataHealth({source,town,registry,projects,mapRecords=null},asOf){
 if(!Array.isArray(source.sources)||!Array.isArray(town.checks)||!Array.isArray(registry.businesses)||!Array.isArray(projects))throw Error("Invalid public health inputs");
 const age=d=>{if(typeof d!=="string")return null;const n=Date.parse(d);return Number.isFinite(n)&&n<=Date.parse(asOf)?Math.floor((Date.parse(asOf)-n)/86400000):null};
 const counts={available:0,source_error:0,not_connected:0,empty_source:0,review:0,unknown:0};
 const map=new Map();
 const area=name=>{if(!map.has(name))map.set(name,{name,records:0,businesses:0,homes:0,missingSources:0,dateConflicts:0,reviewDue:0,sourceErrors:0,unconnected:0,countyBacked:0,withoutAlternative:0});return map.get(name)};
 for(const s of source.sources){const k=Object.hasOwn(counts,s.status)?s.status:"unknown";counts[k]++;const a=area(String(s.area));if(k==="source_error")a.sourceErrors++;if(k==="not_connected"){a.unconnected++;if(Array.isArray(s.alternatives)&&s.alternatives.some(x=>x.status==="available"))a.countyBacked++;else a.withoutAlternative++;}}
 for(const p of projects){const a=area(String(p.town));a.records++;if(p.group==="homes")a.homes++;if(!p.record_source)a.missingSources++;if(p.date_conflict)a.dateConflicts++;}
 for(const b of registry.businesses){const a=area(String(b.town));a.businesses++;const days=age(b.verified);if(b.review_due||days===null||days>90)a.reviewDue++;}
 const freshness={sourceReportDays:age(source.generated),townReportDays:age(town.built),availableWithoutCheck:0,availableStaleCheck:0};
 for(const row of source.sources){
  if(row.status!=="available")continue;
  const checked=age(row.checked);
  if(checked===null)freshness.availableWithoutCheck++;
  else if(checked>7)freshness.availableStaleCheck++;
 }
 freshness.sourceReportStale=freshness.sourceReportDays===null||freshness.sourceReportDays>2;
 freshness.townReportStale=freshness.townReportDays===null||freshness.townReportDays>7;
 const sourceQueue=source.sources.flatMap(s=>{
  const status=Object.hasOwn(counts,s.status)?s.status:"unknown";
  const alternative=Array.isArray(s.alternatives)&&s.alternatives.some(x=>x.status==="available");
  const days=age(s.last_success);
  let priority,action;
  if(status==="source_error"){priority=1;action=Object.values(s.access_denials||{}).some(code=>[401,403,429].includes(code))?"Access limited; seek an authorized source and retain cache":"Repair failing source; preserve cached records";}
  else if(status==="not_connected"&&!alternative){priority=2;action="Find and validate a direct public source";}
  else if(status==="empty_source"){priority=3;action="Check scope, filters and source availability";}
  else if(status==="not_connected"){priority=4;action="Research direct source; county alternative available";}
  else if(status==="unknown"||status==="review"){priority=5;action="Review source configuration and evidence";}
  else if(days!==null&&days>7){priority=6;action="Recheck last successful extraction";}
  else return [];
  if(priority===4&&s.alternatives.some(x=>x.status==='available'&&x.url==='../county-leads/cumberland/')){
   action="County totals only. Find a direct town map for individual projects.";
  }
  return [{area:String(s.area||"Unknown"),source:String(s.source||"Unnamed source"),status,priority,action,alternative,
   review:review.rows.find(x=>x.area===s.area&&x.source===s.source)||null,
   backups:(Array.isArray(s.alternatives)?s.alternatives:[]).filter(x=>x.status==='available'&&/^\.\.\/county-leads\/[a-z-]+\/$/.test(x.url)).map(x=>({note:x.label,url:'https://nextnearby.onrender.com/'+x.url.slice(3)})),
   issues:Array.isArray(s.issues)?s.issues.filter(x=>typeof x==="string"&&x.length<=200).slice(0,100):[],
   pendingCaseIds:Array.isArray(s.pending_case_ids)?s.pending_case_ids.filter(v=>typeof v==="string"&&/^[A-Z0-9-]{3,40}$/.test(v)):[],lastSuccess:s.last_success||null,checked:s.checked||null}];
 }).sort((a,b)=>a.priority-b.priority||a.area.localeCompare(b.area)||a.source.localeCompare(b.source));
 const rawDurham=source.sources.find(s=>s.area==="Durham"&&s.durham_coverage)?.durham_coverage;
 const validStatus=v=>["available","unavailable","source_error","empty_source"].includes(v)?v:"unknown";
 const durhamCoverage=rawDurham?{checked:typeof rawDurham.checked==="string"?rawDurham.checked:null,council:validStatus(rawDurham.council),boards:Object.fromEntries(["board of adjustment","historic preservation commission","joint city-county planning committee","planning commission"].map(name=>[name,validStatus(rawDurham.boards?.[name])])),minutes:validStatus(rawDurham.minutes),cachedMinutes:Number.isSafeInteger(rawDurham.cached_minutes)&&rawDurham.cached_minutes>=0?rawDurham.cached_minutes:0}:null;
 const towns=town.checks.map(x=>({slug:x.town,checked:x.checked||null,broken:Array.isArray(x.broken)?x.broken.length:0,stale:age(x.checked)===null||age(x.checked)>7}));
 const areas=[...map.values()].sort((a,b)=>b.sourceErrors-a.sourceErrors||b.withoutAlternative-a.withoutAlternative||b.reviewDue-a.reviewDue||b.missingSources-a.missingSources||a.records-b.records||a.name.localeCompare(b.name));
 for(const a of areas)a.coverageQuality=townQuality(projects.filter(p=>p.town===a.name),source.sources.filter(s=>s.area===a.name),Array.isArray(mapRecords)?mapRecords.filter(p=>p.town===a.name):null,asOf);
 const gaps=new Map();
 for(const s of source.sources){
  if(!['not_connected','source_error'].includes(s.status))continue;
  const alternative=Array.isArray(s.alternatives)&&s.alternatives.some(x=>x.status==='available');
  const action=s.status==='source_error'?'Repair published feed':alternative?'Verify alternative coverage':'Find official source';
  const label=action+' · '+s.source;
  if(!gaps.has(label))gaps.set(label,[]);
  gaps.get(label).push(String(s.area));
 }
 const audit=[...gaps].map(([label,names])=>({label,names:names.sort()}));
 const coverageOverview={
  reportedAreas:new Set(source.sources.map(s=>String(s.area||"Unknown"))).size,
  areasNeedingAttention:new Set(sourceQueue.map(s=>s.area)).size,
  reportedSources:source.sources.length,
  sourcesNeedingAttention:sourceQueue.length,
  highPriorityTasks:sourceQueue.filter(s=>s.priority<=2).length,
  scope:"Published source reports only; not a complete municipal census or a live availability check."
 };
 const raleighRows=projects.filter(p=>p.slug==="raleigh"||(!p.slug&&p.town==="Raleigh")).map(p=>({id:String(p.id||""),name:String(p.name||"Unnamed project"),group:String(p.group||"unknown"),stage:String(p.stage||"unknown"),source:typeof p.record_source==="string"?p.record_source:null}));
 const raleighCoverage={records:raleighRows,businesses:registry.businesses.filter(b=>b.town==="Raleigh").length,sourceRows:source.sources.filter(s=>s.area==="Raleigh").map(s=>({source:String(s.source||"Unknown"),status:String(s.status||"unknown"),checked:s.checked||null})),asOf,scope:"Published search records, not a complete census."};
 const quality=qualityReview(projects,registry.businesses,areas,asOf);
 for(const item of quality.findings)if(item.kind==='project_date_conflict')item.review=review.timelines.find(t=>item.ids.includes(t.id))||null;
 return {reported:source.sources.map(s=>({area:String(s.area||"Unknown"),source:String(s.source||"Unknown"),status:String(s.status||"unknown")})),releaseLedger,audit,freshness,sourceQueue,coverageOverview,durhamCoverage,raleighCoverage,quality,asOf,sourceGenerated:source.generated||null,townBuilt:town.built||null,counts,summary:{countyBacked:areas.reduce((n,a)=>n+a.countyBacked,0),withoutAlternative:areas.reduce((n,a)=>n+a.withoutAlternative,0),projects:projects.length,businesses:registry.businesses.length,missingSources:areas.reduce((n,a)=>n+a.missingSources,0),dateConflicts:areas.reduce((n,a)=>n+a.dateConflicts,0),reviewDue:areas.reduce((n,a)=>n+a.reviewDue,0),staleTowns:towns.filter(t=>t.stale).length,brokenLinks:towns.reduce((n,t)=>n+t.broken,0)},areas,towns};
}
// Optional owner-side summary supplied by a trusted deployment configuration.
 // Never substitute zeros for a missing report or accept unverified publication flags.
export function recoveryOverview(raw,now=Date.now()){
 if(typeof raw!=="string"||raw.length>32768)return {status:"unavailable"};
 try{
  const d=JSON.parse(raw),count=n=>Number.isSafeInteger(n)&&n>=0&&n<=1000000;
  const checked=Date.parse(d.checked_at);
  if(d.schema_version!==1||d.publication_allowed!==false||!Number.isFinite(checked)||checked>now||!count(d.observed_unique_sources)||!count(d.recovered_in_batch))throw Error();
  const statuses={};
  for(const k of ["reachable","not_found","redirect_review","restricted_or_rate_limited","server_error","network_error","method_unsupported","http_error"]){
   const n=d.last_observed_status_counts?.[k]??0;if(!count(n))throw Error();statuses[k]=n;
  }
  if(Object.values(statuses).reduce((a,b)=>a+b,0)!==d.observed_unique_sources||d.recovered_in_batch>d.observed_unique_sources)throw Error();
  return {status:"available",checkedAt:new Date(checked).toISOString(),stale:now-checked>48*3600000,observedSources:d.observed_unique_sources,recoveredInBatch:d.recovered_in_batch,statuses,publicationAllowed:false};
 }catch{return {status:"unavailable"}}
}
import {hosting} from '../hosting-config.mjs';
const origin=hosting().publicOrigin;
const inputs=new WeakMap();
export const healthInputs=report=>inputs.get(report);
let cached=null,pending=null;
export async function loadDataHealth(fetcher=fetch){
 if(cached&&Date.now()-cached.at<300000)return cached.data;
 if(pending)return pending;
 pending=(async()=>{const entries=await Promise.all(Object.entries({source:"/source-health/status.json",town:"/town-health.json",registry:"/business-verification/registry.json",projects:"/search/projects.json"}).map(async([k,path])=>{const r=await fetcher(origin+path,{signal:AbortSignal.timeout(10000),redirect:"error"});if(!r.ok)throw Error("Public report unavailable");return [k,await r.json()]}));let mapRecords=null;try{const response=await fetcher(origin+'/map/projects.json',{signal:AbortSignal.timeout(10000),redirect:'error'});if(response.ok){const m=await response.json();if(Array.isArray(m.records))mapRecords=m.records}}catch{}const data=dataHealth({...Object.fromEntries(entries),mapRecords},new Date().toISOString());inputs.set(data,Object.fromEntries(entries));let recoveryRaw;try{recoveryRaw=readFileSync(new URL('./research-recovery-summary.json',import.meta.url),'utf8')}catch{}data.recovery=recoveryOverview(recoveryRaw??process.env.NN_RESEARCH_RECOVERY_SUMMARY);cached={at:Date.now(),data};return data;})();
 try{return await pending}finally{pending=null}
}
