import {readFileSync} from 'node:fs';
import {healthInputs,loadDataHealth} from './data-health.mjs';
import {sitemapPaths} from './seo-monitor.mjs';
import {hosting} from '../hosting-config.mjs';
const origin=hosting().reportOrigin;
const east=new Intl.DateTimeFormat('sv-SE',{timeZone:'America/New_York',dateStyle:'short',timeStyle:'short'});
const hour=3600000;
export function cadence(now,last={}){
 const slot=Math.floor(now/hour),local=east.format(now),date=local.slice(0,10);
 const morning=Number(local.slice(11,13))>=7;
 return {slot,date,daily:morning&&last.daily!==date,weekly:morning&&(!last.weekly||Date.parse(date)-Date.parse(last.weekly)>=7*24*hour)};
}
export async function retry(fn,sleep=ms=>new Promise(r=>setTimeout(r,ms))){
 for(let i=0;i<3;i++){
  try{
   const r=await fn();
   if(i===2||![408,500,502,503,504].includes(r.status)||r.headers?.has('retry-after'))return r;
   await r.body?.cancel();
  }catch(e){if(i===2||!['TimeoutError','TypeError','AbortError'].includes(e.name))throw e}
  await sleep(1000*2**i);
 }
}
async function published(url,options){
 const r=await retry(()=>fetch(url,{...options,signal:AbortSignal.timeout(8000),redirect:'error'}));
 if(!r.ok)throw Error('Publication unavailable');
 return r;
}
const key=r=>r.area+' · '+r.source;
export function sourceFindings(report,raw){
 const rows=new Map();
 for(const item of report.sourceQueue){
  const s=raw.sources.find(x=>key(x)===key(item));
  const blocked=Object.entries(s?.access_denials||{}).find(([,v])=>[401,403,429].includes(v));
  const id=blocked?item.area+' · '+blocked[0]+' HTTP '+blocked[1]:key(item);
  const x=rows.get(id)||{id,kind:'source',detail:'',links:[]};
  x.detail+=[item.source,item.status,item.review?.note,...item.issues,...item.backups.map(b=>b.note)].filter(Boolean).join(' · ')+'\n';
  x.links=[...new Set([...x.links,item.review?.url,...item.backups.map(b=>b.url)].filter(Boolean))];
  rows.set(id,x);
 }
 return [...rows.values()];
}
// Never change a collector outcome. A confirmed success proves a check on that day only.
export function reconcile(state,raw,at){
 const changes=[],matches=[];
 for(const s of raw.sources){
  if(s.status!=='available'||s.checked||!/^\d{4}-\d\d-\d\d$/.test(s.last_success)||s.last_success>raw.generated||!Number.isFinite(Date.parse(s.last_success))||new Date(s.last_success).toISOString().slice(0,10)!==s.last_success)continue;
  matches.push({id:key(s),value:s.last_success,field:'confirmedCheck',evidence:'last_success'});
 }
 const eligible=new Map(matches.map(x=>[x.id,x]));
 state.repairs??={};state.holds??={};
 for(const [id,old] of Object.entries(state.repairs)){
  if(old.field==='confirmedCheck'&&eligible.get(id)?.value!==old.value){
   changes.push({id,before:old,after:null,reason:'superseded'});delete state.repairs[id];
  }
 }
 state.pending=[];
 for(const x of matches){
  if(state.repairs[x.id])continue;
  if(state.paused||state.holds[x.id]){state.pending.push(x);continue}
  const after={...x,at,automatic:true};
  state.repairs[x.id]=after;changes.push({id:x.id,before:null,after});
 }
 return changes;
}
export function decide(state,action,id,at){
 if(action==='pause'||action==='resume'){
  const before=!!state.paused;state.paused=action==='pause';return {before,after:state.paused};
 }
 const prior=state.repairs?.[id];
 if(action==='rollback'&&prior){
  const issue=state.issues?.find(x=>x.id===id);
  if(prior.field==='reference'&&issue)issue.links=prior.previousLinks||[];
  const source=state.sources?.find(x=>x.id===id);
  if(prior.field==='confirmedCheck'&&source){source.confirmed=null;source.score=null}
  delete state.repairs[id];state.holds[id]=true;
  if(prior.field==='confirmedCheck')state.pending.push(prior);
  return {id,before:prior,after:null};
 }
 const proposal=[...(state.pending||[]),...(state.candidates||[])].find(x=>x.id===id);
 if(action!=='approve'||prior||!proposal)throw Error('No current suggestion');
 const after={...proposal,at,automatic:false};
 if(after.field==='reference'){
  if(Date.parse(at)-Date.parse(after.evidence)>7*24*hour)throw Error('Expired suggestion');
  const issue=state.issues.find(x=>x.id===id);
  after.previousLinks=issue.links||[];issue.links=[...new Set([after.value,...after.previousLinks])];
 }else{
  const source=state.sources?.find(x=>x.id===id);
  if(source){source.confirmed=after.value;source.score=Date.parse(at)-Date.parse(after.value)<8*24*hour?100:50}
 }
 state.repairs[id]=after;delete state.holds[id];
 state.pending=state.pending.filter(x=>x.id!==id);
 return {id,before:null,after};
}
const catalog=JSON.parse(readFileSync(new URL('./autocare-catalog.json',import.meta.url)));
export function coverage(paths,raw){
 const links=new Set(paths),areas=new Set(raw.source.sources.map(s=>s.area)),checks=new Set(raw.town.checks.map(t=>t.town));
 const gaps=[];
 for(const [kind,prefix] of [['towns','/'],['counties','/counties/'],['regions','/regions/']]){
  for(const slug of catalog[kind]){
   const path=prefix+slug+'/';
   if(!links.has(path)||kind==='towns'&&!checks.has(slug))gaps.push({kind:'coverage',id:path,detail:'Directory or town check missing'});
  }
 }
 for(const name of new Set(raw.projects.map(p=>p.town)))if(!areas.has(name))gaps.push({kind:'coverage',id:name,detail:'No source report'});
 return gaps;
}
export function compare(raw,state){
 const snapshot={},changes=[];
 for(const [type,rows] of [['business',raw.registry.businesses],['project',raw.projects]]){
  for(const r of rows){
   if(!r.id)continue;
   const id=type+':'+r.id,value=type==='business'?[r.status,r.location,r.town]:[r.stage];
   const before=state.snapshot?.[id];
   if(before&&JSON.stringify(before)!==JSON.stringify(value))changes.push({id,kind:type,detail:r.name,before,after:value});
   snapshot[id]=value;
  }
 }
 return {snapshot,changes};
}
export async function checkReference(ref,request=fetch){
 const r=await retry(()=>request(ref.url,{redirect:'manual',signal:AbortSignal.timeout(5000),headers:{'User-Agent':'NextNearby source review (+'+origin+'/about/)'}}));
 const status=r.status;
 if(status!==200||!r.headers.get('content-type')?.includes('text/html')){
  await r.body?.cancel();return {status,valid:false};
 }
 const reader=r.body.getReader();let body='';
 try{
  while(body.length<100000){
   const {value,done}=await reader.read();if(done)break;
   body+=new TextDecoder().decode(value);
  }
 }finally{await reader.cancel()}
 const text=body.replace(/<(script|style)\b[^>]*>[\s\S]*?<\/\1>/gi,' ').replace(/<[^>]*>/g,' ').replace(/\s+/g,' ');
 const topic=ref.source==='Development map'?/planning|zoning|development|land use/i:/agenda|minutes|meeting/i;
 return {status,valid:text.toLowerCase().includes(ref.area.toLowerCase())&&topic.test(text)&&!/captcha|access denied|page not found/i.test(text)};
}
async function discover(state,report,at){
 const refs=catalog.refs.filter(r=>report.sourceQueue.some(x=>key(x)===key(r)&&x.status==='not_connected'));
 state.probes??={};state.blocks??={};
 const now=Date.parse(at);
 const ref=refs.filter(r=>!state.blocks[new URL(r.url).hostname]&&(!state.probes[key(r)]||now-Date.parse(state.probes[key(r)].at)>=24*hour))
  .sort((a,b)=>(state.probes[key(a)]?.at||'').localeCompare(state.probes[key(b)]?.at||''))[0];
 if(ref){
  const result=await checkReference(ref).catch(()=>({valid:false,status:0}));
  if([401,403,429].includes(result.status))state.blocks[new URL(ref.url).hostname]=at;
  state.probes[key(ref)]={...result,at,url:ref.url};
 }
 state.candidates=refs.flatMap(r=>{
  const probe=state.probes[key(r)];
  return probe?.valid&&probe.url===r.url&&now-Date.parse(probe.at)<7*24*hour?
   [{id:key(r),field:'reference',value:r.url,evidence:probe.at}]:[];
 });
}
export function searchCheck(rows,base,now){
 if(!Array.isArray(rows))return 'Could not load the saved Google report. Refresh Google and retry.';
 const g=rows[0];
 if(!g)return 'No Google report saved for this site. Open Google and check the connection.';
 const age=now-Date.parse(g.checked_at);
 if(!Number.isFinite(age)||age < -300000||age>24*hour)return 'Google report needs a fresh check. Open Google and refresh.';
 const data=g.summary;
 if(data?.propertyStatus!==200)return 'Check access to the Google property for this site.';
 if(data.sitemapStatus!==200||data.sitemap?.path!==base+'/sitemap.xml')return 'Check the sitemap address in Search Console.';
 if(data.sitemap.errors)return 'Google reported sitemap errors. Review the sitemap in Search Console.';
 if(data.sitemap.pending)return 'Google is processing the sitemap. Check again later.';
 if(data.sitemap.errors!==0||data.sitemap.pending!==false)return 'Sitemap processing details are unavailable.';
 return null;
}
async function sweep(state,db,manual,now,progress){
 const at=new Date(now).toISOString(),due=cadence(now,state);
 progress.stage="reports";
 const report=await loadDataHealth(published),raw=healthInputs(report);
 if(!raw?.source.sources.length||!raw.projects.length||!raw.registry.businesses.length)throw Error('Incomplete snapshot');
 progress.stage="sources";
 const issues=sourceFindings(report,raw.source);
 for(const x of report.quality.findings){
  if(['coverage_gap','tenant_evidence_checked'].includes(x.kind))continue;
  issues.push({id:x.town+' · '+x.label+' · '+x.ids.join(', '),kind:x.kind,detail:x.review?.note||x.detail,links:x.review?[x.review.url]:x.sources});
 }
 for(const t of report.towns)if(t.stale||t.broken)issues.push({kind:'coverage',id:t.slug,detail:t.broken?'Broken links':'Town check overdue'});
 if(report.freshness.sourceReportStale)issues.push({id:'Source report',kind:'coverage',detail:'Overdue'});
 if(report.quality.truncated)issues.push({id:'Review limit',kind:'coverage',detail:'Additional findings in the full review'});
 state.gaps=report.quality.findings.filter(x=>x.kind==='coverage_gap').map(x=>({id:x.town,kind:'coverage',detail:x.detail}));
 if(!state.paused)await discover(state,report,at);
 else state.candidates=(state.candidates||[]).filter(c=>now-Date.parse(c.evidence)<7*24*hour);
 const changes=reconcile(state,raw.source,at);
 for(const [id,old] of Object.entries(state.repairs)){
  if(old.field==='reference'&&!state.candidates.some(c=>c.id===id&&c.value===old.value)){
   changes.push({id,before:old,after:null,reason:'expired'});delete state.repairs[id];
  }
 }
 const full=manual||due.weekly||!state.coverage;
 const daily=manual||due.daily||full||!state.snapshot;
 let transitions=[];
 if(daily){
  progress.stage='search';
  const [seo,xml,google]=await Promise.all([published(origin+'/seo-health.json').then(r=>r.json()),published(origin+'/sitemap.xml').then(r=>r.text()),db('nn_seo_monitor?select=summary,checked_at&id='+(origin==='https://www.explorenextnearby.com'?'eq.2':'eq.1')+'&order=checked_at.desc&limit=1').catch(()=>null)]);
  const paths=sitemapPaths(xml,origin);
  if(!paths.length||!seo.total)throw Error('Invalid sitemap');
  state.search=[];
  if(paths.length!==seo.total||seo.total!==seo.canonicalCount||seo.bilingual?.issueCount||seo.issues?.length||paths.length!==(xml.match(/<loc>/g)||[]).length)state.search.push({id:'Sitemap',kind:'SEO',detail:'Review canonical, language and sitemap checks'});
  const detail=searchCheck(google,origin,now);
  if(detail)state.search.push({id:'Search Console',kind:'SEO',detail});
  for(const row of google?.[0]?.summary?.inventory||[])if(['blocked','fetch','canonical'].includes(row.kind))state.search.push({id:row.path,kind:'SEO',detail:row.kind});
  progress.stage='coverage';
  if(full){state.coverage=coverage(paths,raw);state.weekly=due.date}
  const diff=compare(raw,state);state.snapshot=diff.snapshot;transitions=diff.changes;
  if(transitions.length)state.recent=[...transitions,...(state.recent||[])].slice(0,100);
 }
 const previous=new Map((state.sources||[]).map(s=>[s.id,s]));
 state.sources=raw.source.sources.map(s=>{
  const evidence=state.repairs[key(s)];
  const date=s.checked||(evidence?.field==='confirmedCheck'?evidence.value:null);
  const age=now-Date.parse(date);
  const score=s.status==='available'?(Number.isFinite(age)&&age>=0?(age<8*24*hour?100:50):null):s.status==='source_error'?0:null;
  return {id:key(s),kind:s.status,score,checked:s.checked||null,confirmed:evidence?.field==='confirmedCheck'?evidence.value:null,last:s.last_success||null};
 });
 for(const item of issues){
  const approved=state.repairs[item.id];
  if(approved?.field==='reference')item.links=[...new Set([approved.value,...(item.links||[])])];
 }
 const sourceChanges=state.sources.flatMap(row=>{
  const prior=previous.get(row.id);
  return prior&&Object.keys(row).some(k=>row[k]!==prior[k])?[{id:row.id,before:prior,after:row}]:[];
 });
 const open=[...issues,...state.search,...state.coverage];
 state.issues=[...new Map(open.map(x=>[x.kind+':'+x.id,x])).values()];
 state.overview=report.coverageOverview;
 state.last=at;state.slot=due.slot;
 if(due.daily){
  state.daily=due.date;state.summary={at,issues:state.issues.length,repairs:changes.filter(c=>c.after).length,changes:transitions.length};
 }
 return {action:manual?'manual':'scheduled',at,full,daily,issues:state.issues.length,changes,transitions,sourceChanges,summary:due.daily?state.summary:null};
}
// Rank the existing incidents for display only. Never approve or merge evidence here.
export function ownerActions(issues=[]){
 const rank=row=>{
  if(row.kind==='source'&&/source_error|HTTP (401|403|429)/.test(row.detail+' '+row.id))return 0;
  if(['project_date_conflict','possible_status_conflict','duplicate_business_id','duplicate_project_id','SEO'].includes(row.kind))return 0;
  if(['business_recheck','possible_duplicate_location','linked_status_review'].includes(row.kind))return 1;
  return 2;
 };
 const byKey=new Map();
 for(const row of issues){
  const key=JSON.stringify([row.kind,row.id]);
  const old=byKey.get(key);
  const priority=Math.min(old?.priority??2,rank(row));
  byKey.set(key,{...(old||row),priority,
   detail:[...new Set([old?.detail,row.detail].filter(Boolean))].join(' · '),
   links:[...new Set([...(old?.links||[]),...(row.links||[])])]});
 }
 return [...byKey.values()].sort((a,b)=>a.priority-b.priority||String(a.id).localeCompare(String(b.id)));
}
export function autoCare(db){
 let busy=false;
 async function perform(action,input={}){
  if(busy&&action!=='read')return {status:409};
  if(action!=='read')busy=true;
  try{
   if(action==='scheduled'){
    const [last]=await db('nn_autocare?select=slot:state->>slot&id=eq.1');
    if(Number(last?.slot)===Math.floor(Date.now()/hour))return {status:200,body:{status:'already_checked'}};
   }
   const [{revision,state}]=await db('nn_autocare?id=eq.1');
   const now=Date.now(),at=new Date(now).toISOString();
   if(action==='read'){
    const log=await db('nn_autocare_log?select=recorded_at,event&order=revision.desc&limit=48');
    const {snapshot,...publicState}=state;
    return {status:200,body:{...publicState,issues:ownerActions(publicState.issues),revision,busy,next:new Date((Math.floor(now/hour)+1)*hour).toISOString(),log}};
   }
   if(action==='scheduled'&&state.slot===Math.floor(now/hour))return {status:200,body:{status:'already_checked'}};
   if(action!=='scheduled'&&revision!==input.revision)return {status:409};
   if(action==='run'&&now-Date.parse(state.last)<60000)return {status:429};
   let entry;
   if(['scheduled','run'].includes(action)){
    const progress={stage:'reports'};
    try{entry=await sweep(state,db,action==='run',now,progress);delete state.failed;delete state.failureStage}
    catch{
     const clean=(await db('nn_autocare?id=eq.1'))[0].state;
     if(await db('rpc/nn_autocare_commit',{expected:revision,snapshot:{...clean,failed:at,failureStage:progress.stage},entry:{action:'failed',at,stage:progress.stage}})!==true)return {status:409};
     return {status:502};
    }
   }else{
    if(!['pause','resume','approve','rollback'].includes(action))return {status:400};
    try{entry={at,action,...decide(state,action,input.id,at)}}catch{return {status:409}}
   }
   if(await db('rpc/nn_autocare_commit',{expected:revision,snapshot:state,entry})!==true)return {status:409};
   return {status:200,body:{status:'saved'}};
  }catch{return {status:503}}
  finally{if(action!=='read')busy=false}
 }
 return perform;
}
