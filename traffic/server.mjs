import {hosting} from '../hosting-config.mjs';
import {autoCare} from './autocare.mjs';
import {wayneSummary} from './wayne-summary.mjs';
import {ownerAuth} from './owner-auth.mjs';
import {serveBadge} from './public-badge.mjs';
import {observation,boundedJson,validDecision} from './community-tips.mjs';
import {loadDataHealth} from './data-health.mjs';
import {liveHealth} from './live-seo-health.mjs';
import {checkSEO,google,callback as googleCallback} from './google-oauth.mjs';
import {configured,vault} from './vault.mjs';
import {infrastructureReadiness} from './infrastructure-readiness.mjs';
import http from 'node:http';
import {researchSync} from './research-sync.mjs';
import {executeMunicipalCheck,municipalExecutionStatus,municipalImportsEnabled} from './municipal-execution.mjs';
import {scheduledImport} from './municipal-schedule.mjs';
import {createHash,timingSafeEqual} from 'node:crypto';
import {readFileSync} from 'node:fs';

const owner=ownerAuth();
const research=researchSync();
const deployment=hosting();
const origins=new Set(deployment.publicOrigins);
const dashboardSource=Buffer.from(readFileSync(new URL('./dashboard.html',import.meta.url),'utf8').replaceAll('__NN_PUBLIC_ORIGIN__',deployment.publicOrigin).replace('Live counts reset when the server restarts.','Persistent totals exclude older archives until imported. If storage is unavailable, the report explicitly identifies temporary totals.').replace("'Live totals since '+new Date(d.started).toLocaleString()","(d.persistence==='durable'?'Stored analytics (up to 90 days; older archives separate)': 'Temporary totals since '+new Date(d.started).toLocaleString())"));
const ownerBuild=createHash('sha256').update(dashboardSource).digest('hex').slice(0,20);
const dashboard=Buffer.from(dashboardSource.toString().replace('</head>','<meta name="nn-owner-build" content="'+ownerBuild+'"></head>'));
const ownerIcon=readFileSync(new URL('./owner-icon-v1.png',import.meta.url));
const scriptHash=createHash('sha256').update(dashboard.toString().split('<script>')[1].split('</script>')[0].replace(/\r\n?/g,'\n')).digest('base64');
const key=Buffer.from(process.env.REPORT_KEY||'');
const started=new Date().toISOString();
const securityCounts={denied:0,throttled:0,oversized:0,errors:0,loginRejected:0,codeRejected:0,authThrottled:0,authUnavailable:0};
let authWindow=0,authFailures=0;
function securityEvent(kind){
 securityCounts[kind]++;
 // Log aggregate milestones only, never request headers, keys, bodies or IPs.
 if(securityCounts[kind]===1||securityCounts[kind]%25===0)
 console.log('NN_SECURITY '+JSON.stringify({kind,count:securityCounts[kind],at:new Date().toISOString()}));
}

const pages=new Set(JSON.parse(readFileSync(new URL('./pages.json',import.meta.url))));
const listings=JSON.parse(readFileSync(new URL('./listings.json',import.meta.url)));
const partners=JSON.parse(readFileSync(new URL('./partners.json',import.meta.url)));
async function sandbox(req,res){
 const secret=process.env.STRIPE_TEST_SECRET||'';
 const fail=s=>{res.writeHead(s);res.end()};
 if(!/^sk_test_[a-zA-Z0-9]+$/.test(secret))return fail(503);
 try{
 const body=new URLSearchParams({mode:'payment',success_url:deployment.ownerOrigin+'/?sandbox=returned',cancel_url:deployment.ownerOrigin+'/?sandbox=cancelled',
 'line_items[0][price_data][currency]':'usd','line_items[0][price_data][product_data][name]':'TEST ONLY · NextNearby founding sponsor month','line_items[0][price_data][unit_amount]':'7900','line_items[0][quantity]':'1'});
 const result=await fetch('https://api.stripe.com/v1/checkout/sessions',{method:'POST',headers:{Authorization:'Bearer '+secret},body,redirect:'error',signal:AbortSignal.timeout(8000)});
 const data=await result.json();
 if(!result.ok||data.livemode!==false||!data.id.startsWith('cs_test_')||!data.url.startsWith('https://checkout.stripe.com/'))return fail(502);
 res.writeHead(200,{'Content-Type':'application/json'});res.end(JSON.stringify({url:data.url}));
 }catch{fail(502)}
}
let minute=0,used=0;
const rows=new Map();
let pending=0;
const dbHeaders=()=>({apikey:process.env.NN_SUPABASE_SECRET,'Content-Type':'application/json'});
const maintenance=autoCare(async(path,body)=>{
 if(!configured(process.env))throw Error('Storage unavailable');
 const response=await fetch(dbBase()+path,{method:body?'POST':'GET',headers:dbHeaders(),body:body?JSON.stringify(body):undefined,redirect:'error',signal:AbortSignal.timeout(12000)});
 if(!response.ok)throw Error('Maintenance storage unavailable');
 return response.json();
});

const dbBase=()=>process.env.NN_SUPABASE_URL.replace(/\/$/,'')+'/rest/v1/';
// Process counters only. Only accepted events reach this point.
const writes={stored:0,unconfirmed:0,temporary:0,duplicates:0,lastStored:null,lastUnconfirmed:null};
async function persist(slot,eventKey){
 if(!configured(process.env)){writes.temporary++;return 'temporary'}
 const outcome=await storeSlot(slot,eventKey);
 if(outcome==='stored'){writes.stored++;writes.lastStored=new Date().toISOString()}
 else if(outcome==='duplicate'){writes.duplicates++}
 else{writes.unconfirmed++;writes.lastUnconfirmed=new Date().toISOString()}
 return outcome;
}
async function storeSlot(slot,eventKey){
 if(!configured(process.env)||pending>=20)return 'unconfirmed';
 pending++;
 try{
 const [hour,event,page,via,screen,item,country]=JSON.parse(slot);
 const r=await fetch(dbBase()+'rpc/'+(eventKey?'nn_increment_traffic_once':'nn_increment_traffic'),{method:'POST',headers:dbHeaders(),body:JSON.stringify({...(eventKey?{p_key:eventKey}:{}),p_hour:hour+':00:00Z',p_event:event,p_page:page,p_via:via,p_screen:screen,p_item:item,p_country:country}),redirect:'error',signal:AbortSignal.timeout(5000)});
 if(!r.ok)return 'unconfirmed';
 if(!eventKey)return 'stored';
 const result=await r.json();
 return result===true?'stored':result===false?'duplicate':'unconfirmed';
 }catch{return 'unconfirmed'}finally{pending--}
}
async function reportRows(){
 if(!configured(process.env))throw Error('not configured');
 const result=[],cutoff=new Date(Date.now()-90*86400000).toISOString();
 for(let offset=0;offset<20000;offset+=500){
 const q=new URLSearchParams({select:'hour,event,page,via,screen,item,country,total',hour:'gte.'+cutoff,order:'hour.desc,event,page,via,screen,item,country',limit:'500',offset:String(offset)});
 const r=await fetch(dbBase()+'nn_traffic_hourly?'+q,{headers:dbHeaders(),redirect:'error',signal:AbortSignal.timeout(5000)});
 if(!r.ok)throw Error('database read failed');
 const data=await r.json();if(!Array.isArray(data))throw Error('invalid response');
 for(const x of data)result.push([new Date(x.hour).toISOString().slice(0,13),x.event,x.page,x.via,Number(x.total),x.screen,x.item,x.country]);
 if(data.length<500)return result;
 }
 // Newest hours come first: keep them and flag incomplete history.
 result.truncated=true;
 return result;
}
function localRows(){return Array.from(rows,([s,n])=>{const [hour,event,page,via,screen,item,country]=JSON.parse(s);return [hour,event,page,via,n,screen,item,country]})}
// Global consent-only policy. Legacy configuration cannot enable basic counts.
// Opt-in events may carry a single-use random event key, never a browser ID.
// Keep a bounded in-process set and a short-lived private database receipt; never log keys.
// An uncertain write is not retried: the database may already have committed it.
const recentEvents=new Map();
const eventLifetime=5*60000;
function claimEvent(id){
 if(id===undefined)return 'new'; // older clients remain compatible
 if(typeof id!=='string'||! /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/.test(id))return 'invalid';
 const now=Date.now();
 for(const [key,expires] of recentEvents){
  if(expires>now)break;
  recentEvents.delete(key);
 }
 if(recentEvents.has(id))return 'duplicate';
 if(recentEvents.size>=15000)return 'full';
 recentEvents.set(id,now+eventLifetime);
 return 'new';
}
async function record(body,geo,privacyBlocked=false){
  if(privacyBlocked)return false;
  const payload=JSON.parse(body);
  if(payload?.aggregate===1){
    // Older cached clients may still send minimal events. Validate, then discard.
    return Object.keys(payload).sort().join(',')==='aggregate,event,page'&&payload.event==='view'&&pages.has(payload.page);
  }
  const country=/^[A-Z]{2}$/.test(geo||'')&&geo!=='XX'?geo:'unknown';
  const {event,page,via,screen='unknown',item='',consent}=JSON.parse(body);
  if(consent!==1)return false;
  const eventKey=payload.eventKey;
  if(!['small','medium','large','unknown'].includes(screen)||typeof item!=='string')return false;
  const listing=event==='outbound'&&Object.hasOwn(listings,item)?item:'';
  if(!pages.has(page)||typeof via!=='string'||via.length>100)return false;
  const domain=/^(?:[a-z0-9-]{1,63}\.)+[a-z]{2,24}$/;
  if(event==='sponsor_display'||event==='sponsor_click'){
    const p=partners.placements.find(x=>x.id===via&&x.town===page);
    if(!p||JSON.parse(body).sponsorConsent!==1)return false;
    const at=new Date().toISOString(),slot=JSON.stringify([at.slice(0,13),event,page,via,'unknown','','unknown']);
    if(!rows.has(slot)&&rows.size>=20000)return false;
    const claim=claimEvent(eventKey);if(claim!=='new')return claim==='duplicate';
    rows.set(slot,(rows.get(slot)||0)+1);
    const outcome=await persist(slot,eventKey);
    if(outcome==='duplicate'){const n=rows.get(slot)||0;if(n<=1)rows.delete(slot);else rows.set(slot,n-1);return true}
    const durable=outcome==='stored';console.log('NN_TRAFFIC '+JSON.stringify({at,event,page,via,durable}));return true;
  }
  if(event==='entry'||event==='outbound'){
    if(!domain.test(via)&&!(event==='entry'&&via==='direct'))return false;
  }else if(event==='view'){
    if(!['internal','entry','restored','reload'].includes(via))return false;
  }else if(event==='internal'){
    if(!pages.has(via))return false;
  }else if(event==='browser'){
    if(!['first','returning'].includes(via))return false;
  }else if(event==='town'){
    if(!['business-verification','business-discovery','opening-calendar','map','search'].includes(page)||!pages.has(via))return false;
  }else if(event==='leave'){
    if(!['0-9s','10-59s','1-4m','5m+'].includes(via))return false;
  }else return false;
  const at=new Date().toISOString();
  const slot=JSON.stringify([at.slice(0,13),event,page,via,screen,listing,country]);
  if(!rows.has(slot)&&rows.size>=20000)return false;
  const claim=claimEvent(eventKey);if(claim!=='new')return claim==='duplicate';
  rows.set(slot,(rows.get(slot)||0)+1);
  const outcome=await persist(slot,eventKey);
    if(outcome==='duplicate'){const n=rows.get(slot)||0;if(n<=1)rows.delete(slot);else rows.set(slot,n-1);return true}
    const durable=outcome==='stored';console.log('NN_TRAFFIC '+JSON.stringify({at,event,page,via,screen,listing,country,durable}));
  return true;
}
let tipMinute=0,tipUsed=0,tipPending=0;
async function handle(req,res){
  res.setHeader('Cache-Control','no-store');
  res.setHeader('X-Robots-Tag','noindex, nofollow, noarchive');
  res.setHeader('X-Content-Type-Options','nosniff');
  res.setHeader('Referrer-Policy','no-referrer');
  res.setHeader('X-Frame-Options','DENY');
  res.setHeader('Strict-Transport-Security','max-age=31536000');
  res.setHeader('Permissions-Policy','camera=(), microphone=(), geolocation=()');
  if(req.method==='GET'||req.method==='HEAD')res.setHeader('Cross-Origin-Resource-Policy','same-origin');
  res.setHeader('Content-Security-Policy',"default-src 'none'; connect-src 'self'; img-src 'self' data:; script-src 'sha256-"+scriptHash+"'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'");
  const end=(s,b='')=>{res.writeHead(s);res.end(b)};
  if((req.method==='GET'||req.method==='HEAD')&&['/owner-icon-v1.png','/apple-touch-icon.png','/apple-touch-icon-precomposed.png'].includes(req.url.split('?')[0])){
    res.setHeader('Cache-Control','public, max-age=3600');
    res.writeHead(200,{'Content-Type':'image/png','Content-Length':ownerIcon.length});
    return res.end(req.method==='HEAD'?undefined:ownerIcon);
  }
  if(req.url==='/research-sync/wayne'){
    if(req.method!=='POST')return end(404);
    const result=await research(req);
    if(result.status===401||result.status===403)securityEvent('denied');
    if(result.body)res.setHeader('Content-Type','application/json');
    return end(result.status,result.body?JSON.stringify(result.body):'');
  }
  if(req.url==='/google/scheduled'){
    if(req.method!=='POST')return end(404);
    const secret=process.env.NN_GOOGLE_SCHEDULER_KEY||'';
    const supplied=req.headers.authorization||'';
    if(secret.length<32||typeof supplied!=='string'||supplied.length>512||
       !timingSafeEqual(createHash('sha256').update(supplied).digest(),createHash('sha256').update('Bearer '+secret).digest())){
      securityEvent('denied');return end(401);
    }
    if(process.env.NN_GOOGLE_SCHEDULER!=='enabled')return end(503);
    const result=await checkSEO();
    res.setHeader('Content-Type','application/json');
    return end(['success','not_due'].includes(result?.status)?200:result?.status==='busy'?409:502,JSON.stringify(result||{status:'failed'}));
  }
  if(['/municipal-sync/scheduled','/autocare/scheduled'].includes(req.url)){
    if(req.method!=='POST')return end(404);
    const care=req.url==='/autocare/scheduled';
    const dedicated=care&&process.env.NN_AUTOCARE_SCHEDULER!==undefined;
    const secret=(dedicated?process.env.NN_AUTOCARE_SCHEDULER_KEY:process.env.NN_MUNICIPAL_SCHEDULER_KEY)||'';
    const supplied=req.headers.authorization||'';
    const expected='Bearer '+secret;
    if(secret.length<32||typeof supplied!=='string'||supplied.length>512||
       !timingSafeEqual(createHash('sha256').update(supplied).digest(),createHash('sha256').update(expected).digest())){
      securityEvent('denied');return end(401);
    }
    const enabled=dedicated?process.env.NN_AUTOCARE_SCHEDULER==='enabled'&&secret!==process.env.NN_MUNICIPAL_SCHEDULER_KEY:
      process.env.NN_MUNICIPAL_SCHEDULER==='enabled'&&municipalImportsEnabled();
    if(!enabled||!configured(process.env))return end(503);
    if(req.url==='/autocare/scheduled'){
      const result=await maintenance('scheduled');
      return end(result.status,JSON.stringify(result.body||{}));
    }
    if(municipalExecutionStatus().active)return end(409);
    try{
      const rpc=async(name,body)=>{
        const r=await fetch(dbBase()+'rpc/'+name,{method:'POST',headers:dbHeaders(),body:JSON.stringify(body),redirect:'error',signal:AbortSignal.timeout(8000)});
        if(!r.ok)throw Error('Scheduler database request failed');
        const value=await r.json();if(typeof value!=='boolean')throw Error('Invalid scheduler database response');return value;
      };
      const result=await scheduledImport({enabled:true,ready:true,independent,
        claim:day=>rpc('nn_claim_municipal_schedule',{p_day:day}),
        execute:()=>executeMunicipalCheck({write:true}),
        finish:async(day,status)=>{if(!await rpc('nn_finish_municipal_schedule',{p_day:day,p_status:status}))throw Error('Schedule completion unconfirmed')}
      });
      res.setHeader('Content-Type','application/json');
      return end(result.status==='failed'?502:200,JSON.stringify(result));
    }catch{return end(502)}
  }
  if(req.url.startsWith('/badge/'))return serveBadge(req,res,end);
  if(req.url.startsWith('/auth/'))return owner.route(req,res,(status,body)=>{
    const path=req.url.slice(6);
    if(status===429)securityEvent('authThrottled');
    else if(status===503)securityEvent('authUnavailable');
    else if(status===401&&['login','legacy','recover'].includes(path))securityEvent('loginRejected');
    else if(status===401&&path==='verify')securityEvent('codeRejected');
    return end(status,body);
  });
  if(req.method==='GET'&&req.url.split('?')[0]==='/google/callback')return googleCallback(req,res);
  if(req.method==='GET'&&req.url==='/health')return end(200,'ok');
  if((req.method==='GET'||req.method==='HEAD')&&['/','/dashboard.html','/dashboard'].includes(req.url.split('?')[0])){
    res.writeHead(200,{'Content-Type':'text/html; charset=utf-8','Content-Disposition':'inline','Content-Length':dashboard.length,'X-Owner-Build':ownerBuild,'Cache-Control':'no-store'});
    return res.end(req.method==='HEAD'?undefined:dashboard);
  }
  if(req.method==='POST'&&req.url==='/community-tip'){
    if(!(req.headers.origin===deployment.publicOrigin||(deployment.publicOrigin==='https://explorenextnearby.com'&&req.headers.origin==='https://www.explorenextnearby.com'))||!/^text\/plain(?:;|$)/i.test(req.headers['content-type']||''))return end(403);
    res.setHeader('Access-Control-Allow-Origin',req.headers.origin);res.setHeader('Vary','Origin');
    const now=Math.floor(Date.now()/60000);if(now!==tipMinute){tipMinute=now;tipUsed=0}
    if(++tipUsed>12||tipPending>=3){res.setHeader('Retry-After','60');return end(429)}
    if(!configured(process.env))return end(503);
    tipPending++;try{
      const photos=process.env.NN_TIP_PHOTOS==='1';
      const tip=observation(await boundedJson(req,photos?80000:4096),partners.towns,photos);if(!tip)return end(400);
      const r=await fetch(dbBase()+'nn_community_tips?on_conflict=fingerprint',{method:'POST',headers:{...dbHeaders(),Prefer:'resolution=ignore-duplicates,return=minimal'},body:JSON.stringify(tip),redirect:'error',signal:AbortSignal.timeout(5000)});
      if(r.ok)return end(202);
      const failure=await r.json().catch(()=>null);
      if(failure?.code==='P0001'){securityEvent('throttled');res.setHeader('Retry-After','3600');return end(429)}
      return end(503);
    }catch{return end(503)}finally{tipPending--}
  }
  if(req.method==='POST'&&['/autocare','/report','/sandbox','/town-health','/data-health','/seo-health','/performance-report','/vault','/security-health','/infrastructure-health','/monthly-history','/google/status','/google/connect','/google/disconnect','/google/report','/google/history','/google/insights','/tips/list','/tips/review','/development-review/list','/development-review/decision','/development-review/history','/municipal-sync/history','/municipal-sync/status','/municipal-sync/check','/municipal-sync/alerts','/municipal-sync/alert-review','/municipal-sync/alert-history','/municipal-sync/import','/research-sync/summary'].includes(req.url)){
    const supplied=Buffer.from((req.headers.authorization||'').replace(/^Bearer /,''));
    const recovery=owner.legacyEnabled&&key.length>=32&&supplied.length===key.length&&timingSafeEqual(key,supplied);
    if(!recovery&&!await owner.valid(req)){
      const window=Math.floor(Date.now()/60000);
      if(window!==authWindow){authWindow=window;authFailures=0}
      securityEvent('denied');
      if(++authFailures>30){securityEvent('throttled');res.setHeader('Retry-After','60');return end(429)}
      return end(401);
    }
    if(req.url==='/autocare'){
      if(recovery)return end(401);
      const input=await boundedJson(req,1024);
      if(!input||typeof input.action!=='string'||input.action==='scheduled')return end(400);
      const result=await maintenance(input.action,input);
      res.setHeader('Content-Type','application/json');
      return end(result.status,JSON.stringify(result.body||{}));
    }
    if(req.url==='/tips/list'||req.url==='/tips/review'){
      if(!configured(process.env))return end(503);
      try{
       if(req.url==='/tips/list'){
        const r=await fetch(dbBase()+'nn_community_tips?select=id,created_at,town,kind,subject,source,status'+(process.env.NN_TIP_PHOTOS==='1'?',photo_rgb':'')+'&status=eq.pending&order=created_at.asc&limit=100',{headers:dbHeaders(),redirect:'error',signal:AbortSignal.timeout(5000)});
        if(!r.ok)return end(502);const data=await r.json();if(!Array.isArray(data))return end(502);
        res.setHeader('Content-Type','application/json');return end(200,JSON.stringify(data));
       }
       const x=await boundedJson(req);if(!validDecision(x))return end(400);
       const q=new URLSearchParams({id:'eq.'+x.id,status:'eq.pending'});
       const r=await fetch(dbBase()+'nn_community_tips?'+q,{method:'PATCH',headers:{...dbHeaders(),Prefer:'return=representation'},body:JSON.stringify({...(process.env.NN_TIP_PHOTOS==='1'?{photo_rgb:null}:{}),status:x.status,reviewed_at:new Date().toISOString()}),redirect:'error',signal:AbortSignal.timeout(5000)});
       if(!r.ok)return end(502);const data=await r.json();return end(Array.isArray(data)&&data.length===1?204:409);
      }catch{return end(502)}
    }
    if(recovery&&['/google/connect','/google/disconnect'].includes(req.url))return end(401);
    if(req.url.startsWith('/google/'))return google(req,res);
    if(req.url==='/development-review/decision'||req.url==='/development-review/history'){
      // Review mutations and audit history require a current owner session, not the legacy recovery key.
      if(recovery||!await owner.valid(req))return end(401);
      if(!configured(process.env))return end(503);
      try{
        const x=await boundedJson(req,12000);
        if(!x||typeof x!=='object'||Array.isArray(x)||typeof x.source_key!=='string'||!/^[a-zA-Z0-9:_-]{1,240}$/.test(x.source_key))return end(400);
        if(req.url==='/development-review/history'){
          if(Object.keys(x).length!==1)return end(400);
          const q=new URLSearchParams({source_key:'eq.'+x.source_key,select:'id,decision,note,created_at',order:'created_at.desc,id.desc',limit:'100'});
          const r=await fetch(dbBase()+'nn_development_review_events?'+q,{headers:dbHeaders(),redirect:'error',signal:AbortSignal.timeout(8000)});
          if(!r.ok)return end(502);
          const rows=await r.json();if(!Array.isArray(rows)||rows.length>100)return end(502);
          res.setHeader('Content-Type','application/json');return end(200,JSON.stringify({events:rows,limit:100}));
        }
        const states=['pending','needs_evidence','verified','rejected'];
        if(Object.keys(x).length!==4||!states.includes(x.expected_status)||!states.includes(x.decision)||x.decision===x.expected_status||typeof x.note!=='string'||!x.note.trim()||x.note.length>2000)return end(400);
        const r=await fetch(dbBase()+'rpc/nn_record_development_review',{method:'POST',headers:dbHeaders(),body:JSON.stringify({p_source_key:x.source_key,p_expected_status:x.expected_status,p_decision:x.decision,p_note:x.note.trim()}),redirect:'error',signal:AbortSignal.timeout(8000)});
        if(!r.ok)return end(502);
        const changed=await r.json();
        return end(changed===true?204:changed===false?409:502);
      }catch{return end(502)}
    }
    if(req.url==='/research-sync/summary'){
      if(recovery)return end(401);
      try{
        const data=await wayneSummary(process.env);
        res.setHeader('Content-Type','application/json');
        return end(200,JSON.stringify(data));
      }catch{return end(503)}
    }
    if(req.url==='/municipal-sync/import'){
      if(recovery)return end(401);
      if(!municipalImportsEnabled())return end(403);
      if(!configured(process.env))return end(503);
      try{
        const input=await boundedJson(req,1024);
        if(!input||typeof input!=='object'||Array.isArray(input)||Object.keys(input).length!==1||input.confirm!=='review-only-import')return end(400);
        const outcome=await executeMunicipalCheck({write:true});
        if(outcome.status!==200)return end(outcome.status);
        res.setHeader('Content-Type','application/json');
        return end(200,JSON.stringify(outcome.result));
      }catch{return end(502)}
    }
    if(req.url==='/municipal-sync/status'||req.url==='/municipal-sync/check'){
      if(recovery)return end(401);
      if(req.url==='/municipal-sync/status'){
        res.setHeader('Content-Type','application/json');
        return end(200,JSON.stringify({...municipalExecutionStatus(),productionWrites:false,reviewImportsEnabled:municipalImportsEnabled()}));
      }
      if(!configured(process.env)||!municipalExecutionStatus().enabled)return end(503);
      try{
        const input=await boundedJson(req,1024);
        if(!input||typeof input!=='object'||Array.isArray(input)||Object.keys(input).length!==1||input.mode!=='dry-run')return end(400);
        const outcome=await executeMunicipalCheck({write:false});
        if(outcome.status!==200)return end(outcome.status);
        res.setHeader('Content-Type','application/json');
        return end(200,JSON.stringify(outcome.result));
      }catch{return end(502)}
    }
    if(req.url==='/municipal-sync/alert-review'||req.url==='/municipal-sync/alert-history'){
      if(recovery)return end(401);
      if(!configured(process.env))return end(503);
      try{
        const x=await boundedJson(req,12000);
        const review=req.url==='/municipal-sync/alert-review';
        if(!x||typeof x!=='object'||Array.isArray(x)||Object.keys(x).some(k=>!(review?['fingerprint','expected_revision','decision','note']:['fingerprint']).includes(k))||typeof x.fingerprint!=='string'||!/^[0-9a-f]{64}$/.test(x.fingerprint))return end(400);
        if(review){
          if(!Number.isSafeInteger(x.expected_revision)||x.expected_revision<0||x.expected_revision>=1000000||!['acknowledged','needs_evidence','resolved','reopened'].includes(x.decision)||typeof x.note!=='string'||!x.note.trim()||x.note.trim().length>2000)return end(400);
          const r=await fetch(dbBase()+'rpc/nn_record_municipal_alert_review',{method:'POST',headers:{...dbHeaders(),'Content-Type':'application/json'},body:JSON.stringify({p_fingerprint:x.fingerprint,p_expected_revision:x.expected_revision,p_decision:x.decision,p_note:x.note.trim()}),redirect:'error',signal:AbortSignal.timeout(8000)});
          if(!r.ok)return end(502);
          const accepted=await r.json();
          if(accepted===false)return end(409);
          if(accepted!==true)return end(502);
          res.setHeader('Content-Type','application/json');
          return end(200,JSON.stringify({recorded:true,publication_allowed:false}));
        }
        const q=new URLSearchParams({select:'revision,decision,note,created_at',fingerprint:'eq.'+x.fingerprint,order:'revision.desc',limit:'25'});
        const r=await fetch(dbBase()+'nn_municipal_alert_review_events?'+q,{headers:dbHeaders(),redirect:'error',signal:AbortSignal.timeout(8000)});
        if(!r.ok)return end(502);
        const events=await r.json();
        if(!Array.isArray(events)||events.length>25)return end(502);
        res.setHeader('Content-Type','application/json');
        return end(200,JSON.stringify({events,publication_allowed:false}));
      }catch{return end(502)}
    }
    if(req.url==='/municipal-sync/alerts'){
      if(recovery)return end(401);
      if(!configured(process.env))return end(503);
      try{
        const input=await boundedJson(req,1024);
        if(!input||typeof input!=='object'||Array.isArray(input)||Object.keys(input).some(k=>k!=='page'))return end(400);
        const page=input.page??1;
        if(!Number.isSafeInteger(page)||page<1||page>400)return end(400);
        const size=25;
        const q=new URLSearchParams({select:'fingerprint,source_key,changed_fields,previous_values,observed_values,detected_at',order:'detected_at.desc,fingerprint.asc',limit:String(size+1),offset:String((page-1)*size)});
        const r=await fetch(dbBase()+'nn_municipal_change_alerts?'+q,{headers:dbHeaders(),redirect:'error',signal:AbortSignal.timeout(8000)});
        if(!r.ok)return end(502);
        const rows=await r.json();
        if(!Array.isArray(rows)||rows.length>size+1)return end(502);
        res.setHeader('Content-Type','application/json');
        return end(200,JSON.stringify({alerts:rows.slice(0,size),page,has_more:rows.length>size,publication_allowed:false}));
      }catch{return end(502)}
    }
    if(req.url==='/municipal-sync/history'){
      if(recovery)return end(401);
      if(!configured(process.env))return end(503);
      try{
        const q=new URLSearchParams({select:'started_at,finished_at,status,mode,candidates,confirmed,conflicts,duplicate_groups,error_type,new_candidates,changed_candidates,unchanged_candidates,not_observed_candidates',order:'finished_at.desc,id.desc',limit:'30'});
        const r=await fetch(dbBase()+'nn_municipal_sync_runs?'+q,{headers:dbHeaders(),redirect:'error',signal:AbortSignal.timeout(8000)});
        if(!r.ok)return end(502);
        const runs=await r.json();
        if(!Array.isArray(runs)||runs.length>30)return end(502);
        res.setHeader('Content-Type','application/json');
        return end(200,JSON.stringify({runs,limit:30}));
      }catch{return end(502)}
    }
    if(req.url==='/development-review/list'){
      if(!configured(process.env))return end(503);
      try{
        const input=await boundedJson(req);
        if(!input||typeof input!=='object'||Array.isArray(input)||Object.keys(input).some(k=>!['page','category','status','search'].includes(k)))return end(400);
        const page=input.page??1,category=input.category??'',status=input.status??'',search=input.search??'';
        const categories=['','development_review','rezoning','subdivision','commercial_building','commercial_zoning'];
        const statuses=['','pending','needs_evidence','rejected','verified'];
        if(!Number.isSafeInteger(page)||page<1||page>400||!categories.includes(category)||!statuses.includes(status)||typeof search!=='string'||search.length>80||!/^[a-zA-Z0-9 :_-]*$/.test(search))return end(400);
        const pageSize=25,offset=(page-1)*pageSize;
        const q=new URLSearchParams({select:'source_key,source_id,jurisdiction,provisional_city,category,stage,evidence_url,review_status,first_seen_at,last_seen_at,review_flags',order:'source_key.asc',limit:String(pageSize+1),offset:String(offset)});
        if(category)q.set('category','eq.'+category);
        if(status)q.set('review_status','eq.'+status);
        if(search.trim()){
          const term=search.trim().replaceAll('_','\\_');
          q.set('or','(source_key.ilike.*'+term+'*,jurisdiction.ilike.*'+term+'*,provisional_city.ilike.*'+term+'*)');
        }
        const r=await fetch(dbBase()+'nn_development_candidates?'+q,{headers:dbHeaders(),redirect:'error',signal:AbortSignal.timeout(8000)});
        if(!r.ok)return end(502);
        const data=await r.json();
        if(!Array.isArray(data)||data.length>pageSize+1)return end(502);
        res.setHeader('Content-Type','application/json');
        return end(200,JSON.stringify({records:data.slice(0,pageSize),page,limit:pageSize,has_more:data.length>pageSize&&page<400,publication_allowed:false}));
      }catch{return end(502)}
    }
    if(req.url==='/monthly-history'){
      if(recovery||!await owner.valid(req))return end(401);
      if(!configured(process.env))return end(503);
      try{
        const r=await fetch(dbBase()+'rpc/nn_monthly_history',{method:'POST',headers:dbHeaders(),body:'{}',redirect:'error',signal:AbortSignal.timeout(5000)});
        if(!r.ok)throw Error('Monthly archive unavailable');
        const rows=await r.json();
        const events=new Set(['view','entry','internal','outbound','leave']);
        if(!Array.isArray(rows)||rows.length>180||rows.some(x=>!x||typeof x.month_start!=='string'||!/^\d{4}-(0[1-9]|1[0-2])-01$/.test(x.month_start)||!events.has(x.event_type)||typeof x.total!=='number'||!Number.isSafeInteger(x.total)||x.total<0))throw Error('Invalid archive report');
        if(!await owner.valid(req))return end(401);
        res.setHeader('Content-Type','application/json');
        return end(200,JSON.stringify({rows,period:'UTC calendar months',retentionDeletion:false}));
      }catch{return end(503)}
    }
    if(req.url==='/infrastructure-health'){
      // Require the current owner session; recovery key alone cannot access readiness.
      if(recovery||!await owner.valid(req))return end(401);
      const result=await infrastructureReadiness({env:process.env,ownerReady:()=>owner.readiness(),writes,started});
      res.setHeader('Content-Type','application/json');
      return end(200,JSON.stringify(result));
    }
    if(req.url==='/security-health'){
      res.setHeader('Content-Type','application/json');
      return end(200,JSON.stringify({started,scope:'Current server process only',counts:securityCounts,controls:{legacyLogin:owner.legacyEnabled,ownerKey:true,timingSafeComparison:true,failedRequestThrottle:true,httpsHeader:true,noStore:true,frameProtection:true}}));
    }
    if(req.url==='/vault')return vault(req,res);
    if(req.url==='/performance-report'){
      // Only aggregate synthetic measurements; no visitor data or credentials.
      try{
        const data=JSON.parse(readFileSync(new URL('./performance-history.json',import.meta.url),'utf8'));
        if(!Array.isArray(data.reports)||data.reports.length>52)return end(502);
        res.setHeader('Content-Type','application/json');
        return end(200,JSON.stringify(data));
      }catch(error){return end(error.code==='ENOENT'?404:502)}
    }
    if(req.url==='/seo-health'){
      try{const response=await fetch(deployment.publicOrigin+'/seo-health.json',{signal:AbortSignal.timeout(8000),redirect:'error'});if(!response.ok)throw Error();const data=await response.json();if(!Number.isSafeInteger(data.total)||!Array.isArray(data.issues)||!Array.isArray(data.duplicateTitles))throw Error();data.live=await liveHealth().catch(()=>null);res.setHeader('Content-Type','application/json');return end(200,JSON.stringify(data));}catch{return end(502)}
    }
    if(req.url==='/data-health'){try{const data=await loadDataHealth();res.setHeader('Content-Type','application/json');return end(200,JSON.stringify(data));}catch{return end(502)}}
    if(req.url==='/town-health'){
      fetch(deployment.publicOrigin+'/town-health.json',{signal:AbortSignal.timeout(8000),redirect:'error'})
        .then(async r=>{if(!r.ok)throw Error();const data=await r.json();res.setHeader('Content-Type','application/json');end(200,JSON.stringify(data))})
        .catch(()=>end(502));
      return;
    }
    if(req.url==='/sandbox')return sandbox(req,res);
    res.setHeader('Content-Type','application/json');
    let data,persistence;
    try{data=await reportRows();persistence='durable'}catch{data=localRows();persistence='temporary'}
    return end(200,JSON.stringify({started,basicMode:'off',checkedAt:new Date().toISOString(),listings,partners,cloud:configured(process.env),persistence,truncated:data.truncated===true,writes,rows:data}));
  }
  if(req.method!=='POST'||!['/check','/event'].includes(req.url))return end(404);
  if(!origins.has(req.headers.origin)||!/^text\/plain(?:;|$)/i.test(req.headers['content-type']||''))return end(403);
  res.setHeader('Access-Control-Allow-Origin',req.headers.origin);
  res.setHeader('Vary','Origin');
  if(req.url==='/check')return end(204);
  const now=Math.floor(Date.now()/60000);
  if(now!==minute){minute=now;used=0}
  if(++used>3000)return end(429);
  let raw='',size=0;
  req.on('data',part=>{size+=part.length;if(size<=512)raw+=part});
  req.on('end',async()=>{
    if(size>512){securityEvent('oversized');return end(413)}
    try{end(await record(raw,req.headers["cf-ipcountry"],req.headers["sec-gpc"]==="1"||req.headers.dnt==="1")?204:400)}catch{end(400)}
  });
}
http.createServer({requestTimeout:30000,headersTimeout:15000,maxHeaderSize:16384},(req,res)=>{
 Promise.resolve(handle(req,res)).catch(()=>{
 securityEvent('errors');
 if(!res.headersSent)res.writeHead(500);
 res.end();
 });
}).listen(Number(process.env.PORT||10000),'0.0.0.0');

// Exercise the deployed read-only owner handler without sending a bearer key
// over the network, exposing a test route or logging response content.
async function checkOwnerRead(){
 let passed=false;
 try{
  let status;
  const req={method:'POST',url:'/security-health',headers:{authorization:'Bearer '+key.toString()}};
  await handle(req,{
   setHeader(){},writeHead(code){status=code},
   end(body){passed=status===200 && JSON.parse(body).controls?.ownerKey===true}
  });
 }catch{passed=false}
 console.log('NN_OWNER_READ '+(passed?'ok':'failed'));
}
if(process.env.RENDER==='true'||process.env.NN_STARTUP_CHECKS==='enabled'){
 if(owner.legacyEnabled)void checkOwnerRead();
 void owner.readiness().then(ok=>console.log('NN_AUTH_ACCOUNT '+(ok?'ready':'unavailable')))
  .catch(()=>console.log('NN_AUTH_ACCOUNT unavailable'));
}

// Free instances may sleep. Also check on owner report load.
const independent=process.env.NN_INDEPENDENT_SCHEDULER==='enabled';
if(!independent&&process.env.NN_GOOGLE_SCHEDULER!=='disabled'){
 setTimeout(checkSEO,8000).unref();
 setInterval(checkSEO,21600000).unref();
}
// Best effort on free hosting: sleeping instances do not run scheduled probes.
const checkLiveSEO=()=>liveHealth().catch(()=>console.warn('NN_SEO_PERFORMANCE probe unavailable'));
setTimeout(checkLiveSEO,20000).unref();
setInterval(checkLiveSEO,1800000).unref();


// Catch up on a cold start, including delayed Eastern reports. No keep-alive requests.
if(!independent&&configured(process.env)&&process.env.NN_AUTOCARE_SCHEDULER===undefined&&process.env.NN_MUNICIPAL_SCHEDULER==='enabled'){
 const tick=()=>maintenance('scheduled').then(r=>{if(r.status>=500)console.warn('AutoCare check unavailable')});
 setTimeout(tick,15000).unref();
 setInterval(tick,15*60000).unref();
}
