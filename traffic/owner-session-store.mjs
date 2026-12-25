// Server-side encrypted session storage foundation; not yet wired to ownerAuth.
// The dedicated encryption key must be provisioned separately from REPORT_KEY.
import {createHash,createCipheriv,createDecipheriv,randomBytes} from 'node:crypto';
import {configured} from './vault.mjs';
const table='nn_owner_sessions_v1';
const hash=id=>createHash('sha256').update(id).digest('hex');
const validId=id=>typeof id==='string'&&/^[A-Za-z0-9_-]{43}$/.test(id);
const context=(id,expires,revision)=>Buffer.from(JSON.stringify([table,id,expires,revision]));
export function sessionStore({env=process.env,request=fetch,now=Date.now}={}){
 const raw=env.NN_OWNER_SESSION_KEY||'';
 if(!configured(env)||! /^[a-fA-F0-9]{64}$/.test(raw))throw Error('Session storage unavailable');
 const key=Buffer.from(raw,'hex');
 const base=env.NN_SUPABASE_URL.replace(/\/$/,'')+'/rest/v1/'+table;
 async function call(method,query='',body){
  const r=await request(base+query,{method,headers:{apikey:env.NN_SUPABASE_SECRET,'Content-Type':'application/json',Prefer:'return=representation'},body:body===undefined?undefined:JSON.stringify(body),redirect:'error',signal:AbortSignal.timeout(5000)});
  if(!r.ok)throw Error('Session storage operation failed');
  const rows=await r.json();if(!Array.isArray(rows))throw Error('Invalid storage response');return rows;
 }
 function idHash(id){if(!validId(id))throw Error('Invalid session');return hash(id)}
 function seal(id,entry,revision){
  if(entry.stage!=='active'||!Number.isSafeInteger(entry.until)||!Number.isSafeInteger(entry.hard)||Math.min(entry.until,entry.hard)<=now()||entry.hard>now()+55*60000)throw Error('Invalid session lifetime');
  const expires=new Date(Math.min(entry.until,entry.hard)).toISOString();
  // Explicit field selection: no promises, request objects, passwords or OTPs.
  const payload=JSON.stringify({stage:entry.stage,csrf:entry.csrf,access:entry.access,factor:entry.factor,until:entry.until,hard:entry.hard,checked:entry.checked});
  if(Buffer.byteLength(payload)>16000)throw Error('Session payload too large');
  const iv=randomBytes(12),cipher=createCipheriv('aes-256-gcm',key,iv);
  cipher.setAAD(context(id,expires,revision));
  const encrypted=Buffer.concat([cipher.update(payload,'utf8'),cipher.final()]);
  return {session_hash:id,expires_at:expires,revision,sealed:Buffer.concat([iv,cipher.getAuthTag(),encrypted]).toString('base64url')};
 }
 function open(id,row){
  if(row.session_hash!==id||!Number.isSafeInteger(row.revision)||row.revision<1||Date.parse(row.expires_at)<=now())return null;
  const expires=new Date(row.expires_at).toISOString();
  if(typeof row.sealed!=='string'||row.sealed.length>32768)throw Error('Invalid stored session');
  const b=Buffer.from(row.sealed,'base64url');if(b.length<29)throw Error('Invalid stored session');
  const d=createDecipheriv('aes-256-gcm',key,b.subarray(0,12));d.setAAD(context(id,expires,row.revision));d.setAuthTag(b.subarray(12,28));
  const e=JSON.parse(Buffer.concat([d.update(b.subarray(28)),d.final()]).toString('utf8'));
  if(e.stage!=='active'||!Number.isSafeInteger(e.until)||!Number.isSafeInteger(e.hard)||Math.min(e.until,e.hard)<=now()||new Date(Math.min(e.until,e.hard)).toISOString()!==expires)throw Error('Invalid stored session');
  return {entry:e,revision:row.revision};
 }
 return {
  async read(id){const h=idHash(id);const rows=await call('GET','?session_hash=eq.'+h+'&select=session_hash,sealed,expires_at,revision');if(rows.length>1)throw Error('Duplicate session');return rows.length?open(h,rows[0]):null},
  async create(id,entry){const h=idHash(id);const rows=await call('POST','',seal(h,entry,1));if(rows.length!==1||rows[0].session_hash!==h||rows[0].revision!==1)throw Error('Session insert unconfirmed');return 1},
  async update(id,entry,revision){if(!Number.isSafeInteger(revision)||revision<1||revision>=Number.MAX_SAFE_INTEGER)throw Error('Invalid revision');const h=idHash(id);const rows=await call('PATCH','?session_hash=eq.'+h+'&revision=eq.'+revision,seal(h,entry,revision+1));if(!rows.length)return false;if(rows.length!==1||rows[0].session_hash!==h||rows[0].revision!==revision+1)throw Error('Session update unconfirmed');return true},
  async revoke(id){await call('DELETE','?session_hash=eq.'+idHash(id))},
  async prune(){await call('DELETE','?expires_at=lte.'+encodeURIComponent(new Date(now()).toISOString()))}
 };
}
