import {hosting} from '../hosting-config.mjs';
import {monitor,snapshot,windowPT} from './seo-monitor.mjs';
import {collectHistory,readHistory} from './seo-history.mjs';
import {compare,gaps} from './seo-compare.mjs';
import {insights} from './seo-insights.mjs';
import {randomBytes} from 'node:crypto';
import {seal,unseal,challenge} from './google-crypto.mjs';
import {configured} from './vault.mjs';
const scope='https://www.googleapis.com/auth/webmasters.readonly';
const deployment=hosting();
const redirect=deployment.googleCallback;
const property='https://nextnearby.onrender.com/';
const primaryProperty='sc-domain:explorenextnearby.com';
const allowedProperties=[primaryProperty,'https://explorenextnearby.com/',property];
async function discoverProperties(access){
 const r=await request('https://www.googleapis.com/webmasters/v3/sites',{headers:{Authorization:'Bearer '+access}});
 if(!r.ok)throw Error('property discovery');
 const entries=(await r.json()).siteEntry||[];
 return allowedProperties.filter(p=>entries.some(e=>e.siteUrl===p&&['siteOwner','siteFullUser','siteRestrictedUser'].includes(e.permissionLevel)));
}
const states=new Map();
let rejectedIV=null;
let cached=null,inflight=null,busy=false;
const clientId=env=>(env.NN_GOOGLE_CLIENT_ID||'').trim();
const clientSecret=env=>(env.NN_GOOGLE_CLIENT_SECRET||'').trim();
export function configurationIssues(env=process.env){
 const issues=[];
 if(!configured(env))issues.push('Supabase server configuration');
 if(!/^[\w.-]+\.apps\.googleusercontent\.com$/.test(clientId(env)))issues.push('NN_GOOGLE_CLIENT_ID');
 if(!clientSecret(env)||/\s/.test(clientSecret(env)))issues.push('NN_GOOGLE_CLIENT_SECRET');
 if(!/^[a-fA-F0-9]{64}$/.test(env.NN_GOOGLE_TOKEN_KEY||''))issues.push('NN_GOOGLE_TOKEN_KEY');
 return issues;
}
export function ready(env=process.env){return configurationIssues(env).length===0}
const request=(url,opts={})=>fetch(url,{...opts,redirect:'error',signal:AbortSignal.timeout(12000)});
async function db(method='GET',payload){
 const url=process.env.NN_SUPABASE_URL.replace(/\/$/,'')+'/rest/v1/nn_google_token';
 const headers={apikey:process.env.NN_SUPABASE_SECRET,'Content-Type':'application/json',Prefer:'resolution=merge-duplicates,return=minimal'};
 const r=await request(url+(method==='POST'?'?on_conflict=id':'?id=eq.1&select=payload'),{method,headers,...(payload?{body:JSON.stringify({id:1,payload,updated_at:new Date().toISOString()})}:{})});
 if(!r.ok)throw Error('storage');
 if(method==='GET'){const rows=await r.json();if(!Array.isArray(rows)||rows.length>1)throw Error('storage');return rows[0]?.payload||null}
}
async function exchange(fields){
 const r=await request('https://oauth2.googleapis.com/token',{method:'POST',body:new URLSearchParams({...fields,client_id:clientId(process.env),client_secret:clientSecret(process.env)})});
 if(!r.ok){
  const code=(await r.json().catch(()=>null))?.error;
  if(r.status===400&&code==='invalid_grant'&&fields.grant_type==='refresh_token')throw Error('renew');
  throw Error(code==='invalid_client'?'client':'authorization');
 }
 const d=await r.json();if(typeof d.access_token!=='string')throw Error('authorization');return d;
}
function prune(){for(const [k,v] of states)if(v.expires<Date.now())states.delete(k)}
function cookie(value,age){return 'nn_google_state='+value+'; Path=/google/callback; Secure; HttpOnly; SameSite=Lax; Max-Age='+age}
export async function callback(req,res){
 const finish=(ok)=>{res.setHeader('Set-Cookie',cookie('',0));res.writeHead(303,{Location:'/dashboard.html?google='+(ok?'connected':'failed')});res.end()};
 if(!ready()||busy||inflight||collecting)return finish(false);
 prune();const q=new URL(req.url,deployment.ownerOrigin).searchParams;
 const state=q.get('state'),v=states.get(state);
 const supplied=(req.headers.cookie||'').split(';').map(s=>s.trim()).find(s=>s.startsWith('nn_google_state='))?.slice('nn_google_state='.length);
 if(!v||supplied!==state||!q.get('code')||q.has('error'))return finish(false);
 states.clear();busy=true;
 try{const d=await exchange({grant_type:'authorization_code',code:q.get('code'),redirect_uri:redirect,code_verifier:v.verifier});
 if(typeof d.refresh_token!=='string'||!d.scope?.split(' ').includes(scope))throw Error('scope');
 if(v.renewIV){
  if(!(await discoverProperties(d.access_token)).length)throw Error('property');
  if((await db())?.iv!==v.renewIV||rejectedIV!==v.renewIV)throw Error('changed');
 }
 await db('POST',seal(d.refresh_token));rejectedIV=null;cached=null;finish(true);
 }catch{finish(false)}finally{busy=false}
}
async function report(preferred){
 const payload=await db();if(!payload)return null;
 let d;
 try{
  d=await exchange({grant_type:'refresh_token',refresh_token:unseal(payload)});
  rejectedIV=null;
 }catch(e){
  if(e.message==='renew'){rejectedIV=payload.iv;cached=null}
  throw e;
 }
 const available=await discoverProperties(d.access_token);
 if(!available.length||(preferred&&!available.includes(preferred)))throw Error('property');
 const selected=preferred||available[0];
 const result={...windowPT(),property:selected,availableProperties:available,updated:new Date().toISOString(),failures:{}};
 await Promise.all([['dates',['date']],['queries',['query']],['pages',['page']],['queryPages',['query','page']]].map(async ([key,dimensions])=>{
 result[key]=[];
 try{
 const r=await request('https://www.googleapis.com/webmasters/v3/sites/'+encodeURIComponent(selected)+'/searchAnalytics/query',{method:'POST',headers:{Authorization:'Bearer '+d.access_token,'Content-Type':'application/json'},body:JSON.stringify({startDate:result.start,endDate:result.end,dimensions,rowLimit:key==='dates'?180:key==='queryPages'?500:250,dataState:'all',type:'web'})});
 if(!r.ok){result.failures[key]=r.status;return}
 const data=await r.json();
 if(key==='dates')result.incomplete=data.metadata?.first_incomplete_date||data.metadata?.firstIncompleteDate||null;
 if(!data||typeof data!=='object'||Array.isArray(data)||('rows' in data&&(!Array.isArray(data.rows)||!data.rows.every(row=>
  typeof row?.keys?.[0]==='string'&&row.keys[0].trim()&&
  [row.clicks,row.impressions,row.position].every(n=>Number.isFinite(n)&&n>=0)&&row.clicks<=row.impressions)))){
  result.failures[key]='unavailable';return;
 }
 result[key]=(data.rows||[]).map(x=>({name:String(x.keys[0]),...(key==='queryPages'?{page:String(x.keys[1]||'')}:{}),clicks:Number(x.clicks),impressions:Number(x.impressions),position:Number(x.position)}));
 }catch{result.failures[key]='unavailable'}
 }));
 const counts={start:result.start,end:result.end,days:result.dates.length,queries:result.queries.length,pages:result.pages.length,failures:result.failures,incomplete:result.incomplete};
 result.monitor=await monitor(d.access_token,request,counts,selected).catch(()=>null);
 // Independent of inspections, so a cached or failed inspection run does not block history.
 result.history=await collectHistory(d.access_token,request,Date.now(),process.env,selected).catch(()=>({status:'unavailable',saved:0}));
 return result;
}
let collecting=null;
// Runs on its own token exchange, so history does not wait for the inspection snapshot to expire.
function history(preferred){
 if(!collecting)collecting=(async()=>{
  const payload=await db();if(!payload)return {status:'disconnected',saved:0};
  try{const access=(await exchange({grant_type:'refresh_token',refresh_token:unseal(payload)})).access_token;const available=await discoverProperties(access);if(!available.length||(preferred&&!available.includes(preferred)))return {status:'property_unavailable',saved:0};return await collectHistory(access,request,Date.now(),process.env,preferred||available[0])}
  catch(e){if(e.message==='renew'){rejectedIV=payload.iv;cached=null}return {status:e.message==='renew'?'renew':'unavailable',saved:0}}
 })().catch(()=>({status:'unavailable',saved:0})).finally(()=>{collecting=null});
 return collecting;
}
async function body(req){
 let text='';for await(const chunk of req){text+=chunk;if(text.length>500)throw Error('input')}
 const x=JSON.parse(text||'{}');if(!x||typeof x!=='object')throw Error('input');return x;
}
export async function checkSEO(){
 if(!ready())return {status:'unconfigured'};
 if(busy||inflight||collecting)return {status:'busy'};
 try{
 const scheduledProperty=deployment.publicOrigin==='https://explorenextnearby.com'?primaryProperty:property;
 const previous=await snapshot(request,undefined,scheduledProperty).catch(()=>null);
 if(busy||inflight||collecting)return {status:'busy'};
 if(previous?.version===14&&Date.now()-Date.parse(previous.checked)<21600000)return {status:'not_due',lastCheck:previous.checked,history:(await history(scheduledProperty)).status};
 inflight=report(scheduledProperty).then(data=>{if(data)cached={at:Date.now(),data};return data}).finally(()=>{inflight=null});
 const data=await inflight;
 if(!data)return {status:'disconnected'};
 const m=data.monitor;
 if(!m||m.unsaved||!m.urls?.some(x=>x.status===200&&x.verdict))return {status:'failed'};
 return {status:'success',lastCheck:m.checked,history:data.history?.status};
 }catch(e){const code=['renew','client','authorization','storage'].includes(e.message)?e.message:'temporary';console.warn('NN_SEO scheduled check unavailable '+code);return {status:code==='renew'?'renew':'failed'}}
}
export async function google(req,res){
 const reply=(s,d)=>{res.writeHead(s,{'Content-Type':'application/json'});res.end(JSON.stringify(d))};
 if(!ready())return reply(503,{configured:false,issues:configurationIssues()});
 try{
 if(req.url==='/google/status'){
  const saved=await db();
  return reply(200,{configured:true,connected:!!saved,renew:!!rejectedIV&&saved?.iv===rejectedIV,property:cached?.data?.property||primaryProperty,availableProperties:cached?.data?.availableProperties||[]});
 }
 if(req.url==='/google/history'){
  const options=await body(req);
  const selected=options.property||cached?.data?.property||primaryProperty;
  if(!allowedProperties.includes(selected)||(options.property&&!cached?.data?.availableProperties?.includes(selected)))return reply(403,{error:'Property not authorized'});
  if(options.collect===true&&(busy||inflight||collecting))return reply(409,{error:'A Google update is in progress'});
  const collection=options.collect===true?await history(selected):undefined;
  const rows=await readHistory(request,process.env,selected);
  const empty=rows.filter(r=>!r.queries?.length&&!r.pages?.length).map(r=>r.day).sort();
  return reply(200,{collection,gaps:gaps(rows),empty,...compare(rows,options)});
 }
 if(req.url==='/google/insights'){
  const options=await body(req);
  // A failed read is itself reported as an alert.
  const selected=options.property||cached?.data?.property||primaryProperty;
  if(!allowedProperties.includes(selected)||(options.property&&!cached?.data?.availableProperties?.includes(selected)))return reply(403,{error:'Property not authorized'});
  const origin=selected===property?property:'https://explorenextnearby.com/';
  const [saved,summary,rows,audit]=await Promise.all([db().catch(()=>null),snapshot(request,undefined,selected).catch(()=>null),readHistory(request,process.env,selected).catch(()=>null),
   request(origin+'seo-health.json').then(r=>r.ok?r.json():null).catch(()=>null)]);
  return reply(200,insights({snapshot:summary,history:rows,audit,renew:!!rejectedIV&&saved?.iv===rejectedIV,scheduled:process.env.NN_GOOGLE_SCHEDULER==='enabled'},options));
 }
 if(req.url==='/google/connect'){
 if(busy||inflight||collecting)return reply(409,{});
 const saved=await db();
 if(saved&&(!rejectedIV||saved.iv!==rejectedIV))return reply(409,{});
 prune();if(states.size>=32)return reply(429,{});
 const state=randomBytes(32).toString('base64url'),verifier=randomBytes(48).toString('base64url');
 states.set(state,{verifier,renewIV:saved?.iv,expires:Date.now()+600000});
 res.setHeader('Set-Cookie',cookie(state,600));
 const q=new URLSearchParams({client_id:clientId(process.env),redirect_uri:redirect,response_type:'code',scope,access_type:'offline',prompt:'consent',state,code_challenge:challenge(verifier),code_challenge_method:'S256'});
 return reply(200,{url:'https://accounts.google.com/o/oauth2/v2/auth?'+q});
 }
 if(req.url==='/google/disconnect'){
 if(busy||inflight||collecting)return reply(409,{});
 busy=true;
 try{const p=await db();if(p){const r=await request('https://oauth2.googleapis.com/revoke',{method:'POST',body:new URLSearchParams({token:unseal(p)})});if(!r.ok&&r.status!==400)throw Error('revoke');await db('DELETE')}rejectedIV=null;cached=null;states.clear();return reply(200,{connected:false})}finally{busy=false}
 }
 if(req.url==='/google/report'){
 const options=await body(req);
 const preferred=options.property||undefined;
 if(preferred&&!allowedProperties.includes(preferred))return reply(400,{error:'Unsupported property'});
 if(busy||collecting)return reply(409,{});
 if(inflight)await inflight;
 if(!cached||(preferred&&cached.data?.property!==preferred)||cached.data?.monitor?.unsaved||Date.now()-cached.at>3600000){
 if(!inflight)inflight=report(preferred).then(data=>{cached={at:Date.now(),data};return data}).finally(()=>{inflight=null});
 await inflight;
 }
 if(preferred&&cached?.data?.property!==preferred)return reply(409,{error:'Property report unavailable'});
 return reply(200,{connected:!!cached.data,report:cached.data});
 }
 return reply(404,{});
 }catch(e){
  if(req.url==='/google/report'&&e.message==='renew'){
   const prior=await snapshot(request).catch(()=>null);
   const last=Date.parse(prior?.checked);
   return reply(502,{renew:true,lastCheck:Number.isFinite(last)?new Date(last).toISOString():null});
  }
  return reply(502,{error:'Google connection or report unavailable'});
 }
}
