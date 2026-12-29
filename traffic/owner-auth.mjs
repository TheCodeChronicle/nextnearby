import {ownerOrigin as origin} from './hosting.mjs';
import {createHash,randomBytes,timingSafeEqual} from 'node:crypto';
import {boundedJson} from './community-tips.mjs';
import {configured} from './vault.mjs';
import {sessionStore,SessionStorageError} from './owner-sessions.mjs';

// Identity pins are not credentials. A re-created account with the same email fails closed.
const identity='2fe0e3fc39b89b9cffaa4d0a7127da64895996f5512a5bf25f7f66c03174dc36';
const mailbox='e56ab6c61b25bb82ea58823d94d41b5ac96868e64d360234e1bfa6e950352cde';

const cookie='__Host-nn-owner';
const minute=60000;
const digest=value=>createHash('sha256').update(value).digest('hex');
const nonce=()=>randomBytes(32).toString('base64url');
const equal=(a,b)=>typeof a==='string' && typeof b==='string' && a.length<=2048 &&
 timingSafeEqual(Buffer.from(digest(a),'hex'),Buffer.from(digest(b),'hex'));
function requireTrue(value){if(!value)throw Error('Unauthorized')}
export function vaultBytes(secret){
 return createHash('sha256').update('NextNearby private office v1/'+secret).digest('base64');
}

export function ownerAuth({env=process.env,request=fetch,now=Date.now,pin=identity,emailHash=mailbox}={}){
 const sessions=new Map(), limits=new Map();
 let replacement=null,replacementBusy=false;
 // Opt-in until ops/nn_owner_sessions_v1.sql is applied. Only MFA-complete
 // (active) sessions persist; challenges and resets stay in process memory.
 const store=env.NN_PERSISTENT_SESSIONS==='enabled'?sessionStore({env,request,now}):null;
 const legacyEnabled=env.NN_LEGACY_LOGIN===undefined||env.NN_LEGACY_LOGIN==="enabled";
 const legacy=value=>env.REPORT_KEY?.length>=32 && equal(value,env.REPORT_KEY);
 function owner(user){
  return !!(user?.email_confirmed_at && !user.is_anonymous && user.id &&
   digest(user.id+':'+user.email.toLowerCase())===pin && digest(user.email.toLowerCase())===emailHash);
 }
 async function api(path,body,access,method=body?'POST':'GET'){
  requireTrue(configured(env));
  const headers={apikey:env.NN_SUPABASE_SECRET,'Content-Type':'application/json'};
  if(access)headers.Authorization='Bearer '+access;
  const r=await request(env.NN_SUPABASE_URL.replace(/\/$/,'')+'/auth/v1/'+path,{
   method,headers,body:body?JSON.stringify(body):undefined,redirect:'error',signal:AbortSignal.timeout(8000)
  });
  if(!r.ok)throw Object.assign(Error('Authentication unavailable'),{upstreamStatus:r.status});
  return r.status===204?{}:r.json();
 }
 function allow(bucket,count,period){
  const t=now(),recent=(limits.get(bucket)||[]).filter(x=>x>t-period);
  if(recent.length>=count)return false;
  limits.set(bucket,[...recent,t]);return true;
 }
 const stored=s=>!!(store&&s?.stage==='active'&&s.mfa===true&&s.recovery===false&&s.access&&s.factor);
 async function load(id){
  if(!id||!/^[A-Za-z0-9_-]{43}$/.test(id))return null;
  return sessions.get(id)||(store?store.read(id):null);
 }
 // Throws if a persisted session cannot be deleted, so logout never reports a
 // revocation that did not happen.
 async function forget(id,remote=true){
  let s=sessions.get(id);sessions.delete(id);
  if(!s&&store&&typeof id==='string'&&/^[A-Za-z0-9_-]{43}$/.test(id)){s=await store.read(id).catch(()=>null);await store.remove(id)}
  if(remote&&s?.access)void api('logout?scope=local',{},s.access).catch(()=>{});
 }
 function sweep(){
  if(replacement&&!replacementBusy&&replacement.until<=now())replacement=null;
  for(const [id,s] of sessions)if(s.until<=now()||s.hard<=now())void forget(id).catch(()=>{});
 }
 const timer=setInterval(sweep,30000);timer.unref();
 const current=req=>req.headers.cookie?.split(/;\s*/).find(c=>c.startsWith(cookie+'='))?.slice(cookie.length+1);
 const bearer=req=>req.headers.authorization?.startsWith('Bearer ')?req.headers.authorization.slice(7):'';
 function setCookie(res,id){
  res.setHeader('Set-Cookie',cookie+'='+id+'; Path=/; Secure; HttpOnly; SameSite=Strict; Max-Age='+(id?3600:0));
 }
 async function issue(res,stage,access,extra={},expiry=Infinity){
  sweep();requireTrue(sessions.size<64);
  const id=nonce(),csrf=nonce(),active=stage==='active';
  const hard=Math.min(expiry,now()+(active?55:5)*minute);
  const entry={...extra,csrf,stage,access,until:Math.min(hard,now()+(active?15:5)*minute),hard};
  requireTrue(hard>now());
  if(stored(entry))requireTrue(await store.create(id,entry));else sessions.set(id,entry);
  setCookie(res,id);
  return {stage,csrf,...(active?{material:vaultBytes(env.REPORT_KEY),expires:entry.hard}:{})};
 }
 async function session(req){
  sweep();
  if(req.headers.origin!==origin||!bearer(req))return null;
  const id=current(req),s=await load(id);
  if(!s||!equal(bearer(req),s.csrf))return null;
  if(s.until<=now()||s.hard<=now()){await forget(id).catch(()=>{});return null}
  return s;
 }
 async function validity(req){
  try{
   const id=current(req),s=await session(req);
   if(!s||s.stage!=='active')return false;
   if(s.access && now()-s.checked>=30000){
    try{
     if(!s.check)s.check=api('user',null,s.access).then(user=>owner(user)&&user.factors?.some(f=>f.id===s.factor&&f.status==='verified'&&f.factor_type==='totp'));
     if(!await s.check){await forget(id);return false}
    }catch(e){
     if([400,401,403].includes(e.upstreamStatus)){await forget(id);return false}
     return null; // unavailable: deny access without revoking a potentially valid session
    }finally{s.check=null}
    s.checked=now();
    // Conditional update: a session revoked meanwhile is never recreated.
    if(stored(s)&&!await store.update(id,{checked:s.checked}))return false;
   }
   if(stored(s)){
    // Re-read after the upstream await (or a recent cached check). No old row
    // authorizes a new request after it was deleted. Already-running handlers
    // cannot be retroactively cancelled by logout.
    const currentSession=await session(req);
    return stored(currentSession)&&equal(currentSession.csrf,s.csrf)&&equal(digest(currentSession.access),digest(s.access));
   }
   return sessions.get(id)===s;
  }catch{return null}
 }
 async function valid(req){return await validity(req)===true}
 async function route(req,res,end){
  res.setHeader('Content-Type','application/json');
  const reply=(status,body={})=>end(status,JSON.stringify(body));
  if(req.method!=='POST'||req.headers.origin!==origin||req.headers['content-type']?.split(';')[0]!=='application/json')return reply(403);
  const path=req.url.slice(6);
  const id=current(req);
  let s;
  try{s=await session(req)}catch{return reply(503)}
  if(path==='logout'){
   if(!s)return reply(401);
   try{await forget(id)}catch{return reply(503)}
   setCookie(res,'');return reply(200);
  }
  if(path==='resume'){
   // Require both the HttpOnly cookie and tab-scoped proof; never resume a recovery or legacy session.
   if(!s||s.stage!=='active'||s.mfa!==true||s.recovery!==false)return reply(401);
   const state=await validity(req);if(state!==true)return reply(state===null?503:401);
   return reply(200,{stage:'active',csrf:s.csrf,material:vaultBytes(env.REPORT_KEY),expires:s.hard,idleUntil:s.until});
  }
  if(path==='touch'){
   const state=await validity(req);if(state!==true)return reply(state===null?503:401);
   const until=Math.min(s.hard,now()+15*minute);
   if(!stored(s)){s.until=until;return reply(200)}
   try{return reply(await store.update(id,{until})?200:401)}catch{return reply(503)}
  }
  const start=['login','legacy','recover'].includes(path);
  const changing=['authenticator-start','authenticator-finish','authenticator-cancel'].includes(path);
  if(!start&&!changing&&path!=='verify'&&path!=='reset')return reply(404);
  if(start&&!allow(path==='legacy'?'legacy':'password',8,5*minute)){
   res.setHeader('Retry-After','300');return reply(429);
  }
  try{
   const data=await boundedJson(req,4096);
   requireTrue(data && env.REPORT_KEY?.length>=32);
   if(start){
    if(path==='legacy'){
     requireTrue(legacyEnabled&&legacy(data.key));await forget(id);
     return reply(200,await issue(res,'active',null));
    }
    const email=typeof data.email==='string'?data.email.trim().toLowerCase():'';
    requireTrue(digest(email)===emailHash);
    const recovery=path==='recover';
    // Read the generation before the password grant; reset invalidates even
    // an MFA challenge already in flight on another process.
    const generation=store&&!recovery?await store.generation():undefined;
    let auth;
    if(recovery){
     requireTrue(legacy(data.key)&&allow('reset',3,15*minute));
     // Never mail a link or expose a recovery token. The recovery credential
     // alone cannot reset the password or enroll a replacement factor.
     const link=await api('admin/generate_link',{type:'recovery',email});
     requireTrue(owner(link.user||link)&&link.hashed_token);
     auth=await api('verify',{type:'recovery',token_hash:link.hashed_token});
    }else{
     requireTrue(typeof data.password==='string'&&data.password.length>0&&data.password.length<=1024);
     auth=await api('token?grant_type=password',{email,password:data.password});
    }
    const access=auth.access_token;
    requireTrue(access&&owner(auth.user));
    const user=await api('user',null,access);requireTrue(owner(user));
    const factors=user.factors||[];
    let factor=factors.find(f=>f.factor_type==='totp'&&f.status==='verified'),setup;
    if(!factor){
     requireTrue(!recovery&&!factors.some(f=>f.status==='verified'));
     for(const f of factors.filter(f=>f.status==='unverified'&&f.friendly_name==='NextNearby Owner')){
      await api('factors/'+encodeURIComponent(f.id),null,access,'DELETE');
     }
     factor=await api('factors',{factor_type:'totp',friendly_name:'NextNearby Owner',issuer:'NextNearby'},access);
     requireTrue(factor.totp?.secret);
     setup={qr:factor.totp.qr_code,secret:factor.totp.secret};
    }
    requireTrue(factor.id);await forget(id);
    return reply(200,{...await issue(res,'challenge',access,{factor:factor.id,attempts:0,recovery,generation}),setup});
   }
   if(changing){
    requireTrue(s?.stage==='active'&&s.mfa===true&&!s.recovery&&s.access&&await valid(req));
    if(!allow('authenticator-change',12,5*minute))return reply(429);
    requireTrue(!replacementBusy&&(path==='authenticator-cancel'||(typeof data.code==='string'&&/^\d{6}$/.test(data.code))));
    replacementBusy=true;
    try{
     const check=async(access,factor,code)=>{
      const prefix='factors/'+encodeURIComponent(factor);
      const challenge=await api(prefix+'/challenge',{},access);
      requireTrue(challenge.id);
      const verified=await api(prefix+'/verify',{challenge_id:challenge.id,code},access);
      const next=verified.access_token;requireTrue(next);
      const user=await api('user',null,next);
      const claims=JSON.parse(Buffer.from(next.split('.')[1],'base64url').toString());
      requireTrue(owner(user)&&claims.aal==='aal2'&&claims.sub===user.id&&claims.exp*1000>now()&&user.factors?.some(f=>f.id===factor&&f.status==='verified'&&f.factor_type==='totp'));
      const currentSession=await session(req);
      requireTrue(currentSession?.stage==='active'&&equal(currentSession.csrf,s.csrf));
      return {access:next,user};
     };
     if(path==='authenticator-cancel'){
      if(replacement?.id===id)replacement=null;
      return reply(200,{stage:'cancelled'});
     }
     if(path==='authenticator-start'){
      requireTrue(!replacement||replacement.until<=now());
      const checked=await check(s.access,s.factor,data.code);
      const factors=checked.user.factors||[];
      // Do not remove any verified factor during setup.
      const verifiedFactors=factors.filter(f=>f.status==='verified');
      if(verifiedFactors.length!==1)return reply(409,{reason:'multiple-factors'});
      for(const f of factors.filter(f=>f.status==='unverified'&&f.friendly_name==='NextNearby replacement')){
       await api('factors/'+encodeURIComponent(f.id),null,checked.access,'DELETE');
      }
      const next=await api('factors',{factor_type:'totp',friendly_name:'NextNearby replacement',issuer:'NextNearby'},checked.access);
      requireTrue(next.id&&next.id!==s.factor&&next.totp?.secret);
      replacement={id,old:s.factor,next:next.id,access:checked.access,until:Math.min(now()+5*minute,s.hard),attempts:0};
      return reply(200,{setup:{secret:next.totp.secret,qr:next.totp.qr_code}});
     }
     const pending=replacement;
     requireTrue(pending&&pending.id===id&&pending.old===s.factor&&pending.until>now());
     if(++pending.attempts>5){replacement=null;return reply(429)}
     const checked=await check(pending.access,pending.next,data.code);
     // A verified new factor must exist before removing the old one.
     try{
      await api('factors/'+encodeURIComponent(pending.old),null,checked.access,'DELETE');
     }catch{
      replacement=null;
      return reply(409,{reason:'replacement-not-confirmed'});
     }
     replacement=null;
     // Invalidate all local owner sessions and fence outstanding durable challenges.
     // The verified replacement remains available even if session cleanup fails.
     sessions.clear();
     setCookie(res,'');
     try{
      const generation=store?await store.beginReset():undefined;
      await api('logout?scope=global',{},checked.access);
      if(store)await store.finishReset(generation);
     }catch{return reply(503,{reason:'replacement-session-cleanup-unconfirmed'})}
     return reply(200,{stage:'authenticator-changed'});
    }finally{replacementBusy=false}
   }
   requireTrue(s&&!s.busy);
   if(path==='verify'){
    requireTrue(s.stage==='challenge'&&/^\d{6}$/.test(data.code)&&typeof data.code==='string');
    if(++s.attempts>5||!allow('otp',12,5*minute)){await forget(id);return reply(429)}
    s.busy=true;
    try{
     const prefix='factors/'+encodeURIComponent(s.factor);
     const challenge=await api(prefix+'/challenge',{},s.access);
     requireTrue(challenge.id);
     const verified=await api(prefix+'/verify',{challenge_id:challenge.id,code:data.code},s.access);
     const access=verified.access_token;requireTrue(access);
     // Only read assurance from the exact token returned by the trusted
     // verify endpoint, after Supabase has independently validated it.
     const user=await api('user',null,access);
     requireTrue(owner(user)&&user.factors?.some(f=>f.id===s.factor&&f.status==='verified'&&f.factor_type==='totp'));
     const claims=JSON.parse(Buffer.from(access.split('.')[1],'base64url').toString());
     requireTrue(claims.aal==='aal2'&&claims.sub===user.id&&claims.exp*1000>now()&&await session(req)===s);
     await forget(id,false);
     const response=await issue(res,s.recovery?'reset':'active',access,{checked:now(),factor:s.factor,recovery:s.recovery,mfa:true,generation:s.generation},claims.exp*1000);
     return reply(200,response);
    }finally{s.busy=false}
   }
   requireTrue(s.stage==='reset'&&s.recovery);
   if(typeof data.password!=='string'||Array.from(data.password).length<15||data.password.length>256)return reply(400);
   s.busy=true;
   try{
    // Invalidate persisted sessions and pending normal MFA logins before
    // changing the password. If an operation fails, the bounded fence stays
    // closed; never report a completed reset after a storage failure.
    const generation=store?await store.beginReset():undefined;
    sessions.clear();
    setCookie(res,'');
    const updated=await api('user',{password:data.password},s.access,'PUT');
    requireTrue(owner(updated));
    if(store){
     await api('logout?scope=global',{},s.access);
     await store.finishReset(generation);
    }else await api('logout?scope=global',{},s.access).catch(()=>{});
    return reply(200,{stage:'changed'});
   }finally{s.busy=false}
  }catch(err){return reply(err instanceof SessionStorageError?503:401)}
 }
 async function readiness(){
  // Read-only startup check. Never log user details, tokens or factors.
  const data=await api('admin/users?page=1&per_page=100');
  return data.users?.some(owner)===true;
 }
 return {route,valid,validity,legacyEnabled,readiness};
}

