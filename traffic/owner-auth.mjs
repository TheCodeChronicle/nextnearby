import {createHash,randomBytes,timingSafeEqual} from 'node:crypto';
import {boundedJson} from './community-tips.mjs';
import {configured} from './vault.mjs';

// Identity pins are not credentials. A re-created account with the same email fails closed.
const identity='2fe0e3fc39b89b9cffaa4d0a7127da64895996f5512a5bf25f7f66c03174dc36';
const mailbox='e56ab6c61b25bb82ea58823d94d41b5ac96868e64d360234e1bfa6e950352cde';
const origin='https://nextnearby-traffic.onrender.com';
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
  if(!r.ok)throw Object.assign(Error('Authentication unavailable'),{status:r.status});
  return r.status===204?{}:r.json();
 }
 function allow(bucket,count,period){
  const t=now(),recent=(limits.get(bucket)||[]).filter(x=>x>t-period);
  if(recent.length>=count)return false;
  limits.set(bucket,[...recent,t]);return true;
 }
 function forget(id,remote=true){
  const s=sessions.get(id);sessions.delete(id);
  if(remote&&s?.access)void api('logout?scope=local',{},s.access).catch(()=>{});
 }
 function sweep(){
  for(const [id,s] of sessions)if(s.until<=now()||s.hard<=now())forget(id);
 }
 const timer=setInterval(sweep,30000);timer.unref();
 const current=req=>req.headers.cookie?.split(/;\s*/).find(c=>c.startsWith(cookie+'='))?.slice(cookie.length+1);
 const bearer=req=>req.headers.authorization?.startsWith('Bearer ')?req.headers.authorization.slice(7):'';
 function setCookie(res,id){
  res.setHeader('Set-Cookie',cookie+'='+id+'; Path=/; Secure; HttpOnly; SameSite=Strict; Max-Age='+(id?3600:0));
 }
 function issue(res,stage,access,extra={},expiry=Infinity){
  sweep();requireTrue(sessions.size<64);
  const id=nonce(),csrf=nonce(),active=stage==='active';
  const entry={...extra,csrf,stage,access,until:now()+(active?15:5)*minute,hard:Math.min(expiry,now()+(active?55:5)*minute)};
  sessions.set(id,entry);setCookie(res,id);
  return {stage,csrf,...(active?{material:vaultBytes(env.REPORT_KEY),expires:entry.hard}:{})};
 }
 function session(req){
  sweep();
  const s=sessions.get(current(req));
  return s&&req.headers.origin===origin&&equal(bearer(req),s.csrf)?s:null;
 }
 async function authorization(req){
  const s=session(req);
  if(!s||s.stage!=='active')return 401;
  if(s.access && now()-s.checked>=30000){
   try{
    if(!s.check)s.check=api('user',null,s.access).then(user=>owner(user)&&user.factors?.some(f=>f.id===s.factor&&f.status==='verified'));
    if(!await s.check){forget(current(req));return 401}
    s.checked=now();
   }catch(e){
    // Fail closed during temporary outages, but keep the unexpired session
    // so a successful recheck can recover without another password or OTP.
    if(e?.status===401||e?.status===403){forget(current(req));return 401}
    return session(req)===s?503:401;
   }finally{s.check=null}
  }
  return session(req)===s?200:401;
 }
 async function valid(req){return await authorization(req)===200}
 async function route(req,res,end){
  res.setHeader('Content-Type','application/json');
  const reply=(status,body={})=>end(status,JSON.stringify(body));
  if(req.method!=='POST'||req.headers.origin!==origin||req.headers['content-type']?.split(';')[0]!=='application/json')return reply(403);
  const path=req.url.slice(6);
  const s=session(req),id=current(req);
  if(path==='logout'){
   if(!s)return reply(401);
   forget(id);setCookie(res,'');return reply(200);
  }
  if(path==='touch'){
   const status=await authorization(req);
   if(status!==200){if(status===503)res.setHeader('Retry-After','5');return reply(status)}
   s.until=now()+15*minute;return reply(200);
  }
  const start=['login','legacy','recover'].includes(path);
  if(!start&&path!=='verify'&&path!=='reset')return reply(404);
  if(start&&!allow(path==='legacy'?'legacy':'password',8,5*minute)){
   res.setHeader('Retry-After','300');return reply(429);
  }
  try{
   const data=await boundedJson(req,4096);
   requireTrue(data && env.REPORT_KEY?.length>=32);
   if(start){
    if(path==='legacy'){
     requireTrue(legacyEnabled&&legacy(data.key));forget(id);
     return reply(200,issue(res,'active',null));
    }
    const email=typeof data.email==='string'?data.email.trim().toLowerCase():'';
    requireTrue(digest(email)===emailHash);
    const recovery=path==='recover';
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
    requireTrue(factor.id);forget(id);
    return reply(200,{...issue(res,'challenge',access,{factor:factor.id,attempts:0,recovery}),setup});
   }
   requireTrue(s&&!s.busy);
   if(path==='verify'){
    requireTrue(s.stage==='challenge'&&/^\d{6}$/.test(data.code)&&typeof data.code==='string');
    if(++s.attempts>5||!allow('otp',12,5*minute)){forget(id);return reply(429)}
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
     requireTrue(claims.aal==='aal2'&&claims.sub===user.id&&claims.exp*1000>now()&&session(req)===s);
     forget(id,false);
     const response=issue(res,s.recovery?'reset':'active',access,{checked:now(),factor:s.factor,recovery:s.recovery},claims.exp*1000);
     return reply(200,response);
    }finally{s.busy=false}
   }
   requireTrue(s.stage==='reset'&&s.recovery);
   if(typeof data.password!=='string'||data.password.length<12||data.password.length>256)return reply(400);
   s.busy=true;
   try{
    const updated=await api('user',{password:data.password},s.access,'PUT');
    requireTrue(owner(updated));
    for(const other of sessions.keys())forget(other,false);
    setCookie(res,'');
    await api('logout?scope=global',{},s.access).catch(()=>{});
    return reply(200,{stage:'changed'});
   }finally{s.busy=false}
  }catch{return reply(401)}
 }
 async function readiness(){
  // Read-only startup check. Never log user details, tokens or factors.
  const data=await api('admin/users?page=1&per_page=100');
  return data.users?.some(owner)===true;
 }
 return {route,valid,authorization,legacyEnabled,readiness};
}

