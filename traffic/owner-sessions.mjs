import {createCipheriv,createDecipheriv,createHash,hkdfSync,randomBytes} from 'node:crypto';
import {configured} from './vault.mjs';

// Server-only, ephemeral MFA sessions. No plaintext credentials, cookie or CSRF
// proof in the database. The existing application encryption is unchanged.
const table='nn_owner_sessions';
const hash=id=>createHash('sha256').update(id).digest('hex');
const validId=id=>typeof id==='string'&&/^[A-Za-z0-9_-]{43}$/.test(id);
export class SessionStorageError extends Error {
 constructor(){super('Session storage unavailable')}
}
const fail=()=>{throw new SessionStorageError()};
const requireStorage=ok=>{if(!ok)fail()};
export function sessionStore({env,request,now}){
 const key=()=>{
  requireStorage(configured(env)&&env.REPORT_KEY?.length>=32);
  return Buffer.from(hkdfSync('sha256',env.REPORT_KEY,'','NextNearby owner session v1',32));
 };
 function seal(idHash,value){
  const iv=randomBytes(12),c=createCipheriv('aes-256-gcm',key(),iv);
  c.setAAD(Buffer.from(idHash));
  const data=Buffer.concat([c.update(JSON.stringify(value),'utf8'),c.final()]);
  return Buffer.concat([iv,c.getAuthTag(),data]).toString('base64');
 }
 function unseal(idHash,text){
  requireStorage(typeof text==='string'&&text.length<=16384);
  try{
   const raw=Buffer.from(text,'base64');
   const d=createDecipheriv('aes-256-gcm',key(),raw.subarray(0,12),{authTagLength:16});
   d.setAAD(Buffer.from(idHash));d.setAuthTag(raw.subarray(12,28));
   return JSON.parse(Buffer.concat([d.update(raw.subarray(28)),d.final()]).toString('utf8'));
  }catch{fail()}
 }
 async function call(method,path,body){
  requireStorage(configured(env)&&env.REPORT_KEY?.length>=32);
  try{
   const r=await request(env.NN_SUPABASE_URL.replace(/\/$/,'')+'/rest/v1/'+path,{
    method,headers:{apikey:env.NN_SUPABASE_SECRET,'Content-Type':'application/json',Prefer:'return=representation'},
    body:body===undefined?undefined:JSON.stringify(body),redirect:'error',signal:AbortSignal.timeout(5000)
   });
   if(!r.ok)fail();return await r.json();
  }catch{fail()}
 }
 async function rows(method,path,body){const data=await call(method,path,body);requireStorage(Array.isArray(data));return data}
 async function rpc(name,body){return call('POST','rpc/'+name,body)}
 const by=id=>{requireStorage(validId(id));return table+'?id_hash=eq.'+hash(id)};
 const iso=t=>new Date(t).toISOString();
 const generationOK=n=>Number.isSafeInteger(n)&&n>=0;
 return {
  async generation(){
   const data=await rows('GET','nn_owner_session_control?singleton=eq.true&select=generation,blocked_until');
   requireStorage(data.length===1&&generationOK(data[0].generation));
   const blocked=data[0].blocked_until;
   requireStorage(blocked===null||(Number.isFinite(Date.parse(blocked))&&Date.parse(blocked)<=now()));
   return data[0].generation;
  },
  async create(id,{csrf,access,factor,checked,recovery,mfa,until,hard,generation}){
   requireStorage(validId(id)&&validId(csrf)&&mfa===true&&recovery===false&&typeof access==='string'&&!!access&&typeof factor==='string'&&!!factor&&generationOK(generation));
   const id_hash=hash(id);
   const result=await rpc('nn_owner_session_create',{p_generation:generation,p_id_hash:id_hash,
    p_sealed:seal(id_hash,{csrf,access,factor,mfa:true,recovery:false,hard}),
    p_until_at:iso(until),p_hard_at:iso(hard),p_checked_at:iso(checked)});
   requireStorage(typeof result==='boolean');return result;
  },
  async read(id){
   const data=await rows('GET',by(id)+'&select=sealed,until_at,hard_at,checked_at');
   if(!data.length)return null;requireStorage(data.length===1);
   const row=data[0],value=unseal(hash(id),row.sealed);
   const until=Date.parse(row.until_at),hard=Date.parse(row.hard_at),checked=Date.parse(row.checked_at);
   requireStorage(value?.mfa===true&&value.recovery===false&&validId(value.csrf)&&typeof value.access==='string'&&!!value.access&&typeof value.factor==='string'&&!!value.factor&&
    [until,hard,checked].every(Number.isFinite)&&value.hard===hard&&until<=hard&&checked<=hard);
   return {...value,stage:'active',until,hard,checked};
  },
  async update(id,{until,checked}){
   const t=iso(now());
   const data=await rows('PATCH',by(id)+'&until_at=gt.'+t+'&hard_at=gt.'+t,
    {...(until!==undefined?{until_at:iso(until)}:{}),...(checked!==undefined?{checked_at:iso(checked)}:{})});
   requireStorage(data.length<=1);return data.length===1;
  },
  async remove(id){await rows('DELETE',by(id))},
  async beginReset(){const n=await rpc('nn_owner_session_begin_reset',{});requireStorage(generationOK(n));return n},
  async finishReset(generation){requireStorage(generationOK(generation));requireStorage(await rpc('nn_owner_session_finish_reset',{p_generation:generation})===true)}
 };
}
