import {test} from 'node:test';
import assert from 'node:assert/strict';
import {randomBytes,createHash,webcrypto} from 'node:crypto';
import {Readable} from 'node:stream';
import {ownerAuth,vaultBytes} from './owner-auth.mjs';

const origin='https://nextnearby-traffic.onrender.com';
const sha=x=>createHash('sha256').update(x).digest('hex');
const email='example@example.invalid',password=randomBytes(24).toString('hex');
const key=randomBytes(40).toString('hex');
function harness(opts={}){
 let t=Date.now(),cookie='',proof='',enrolled=!!opts.enrolled;
 const calls=[];let newFactor=false,newVerified=false,oldRemoved=false;
 const user=()=>({id:opts.wrong?'different':'expected',email,email_confirmed_at:opts.unconfirmed?null:'confirmed',
  factors:[...(enrolled&&!oldRemoved?[{id:'factor',factor_type:'totp',status:'verified'}]:[]),...(newFactor?[{id:'new-factor',factor_type:'totp',status:newVerified?'verified':'unverified',friendly_name:'NextNearby replacement'}]:[])]});
 const env={NN_LEGACY_LOGIN:opts.mode,NN_SUPABASE_URL:'https://abcdefghijklmnopqrst.supabase.co',NN_SUPABASE_SECRET:'sb_secret_'+randomBytes(18).toString('hex'),REPORT_KEY:key};
 async function request(url,init){
  const path=url.split('/auth/v1/')[1];
  const body=JSON.parse(init.body||'{}');
  calls.push(path);
  const ok=x=>({ok:true,json:async()=>x});
  if(path==='token?grant_type=password'&&body.password===password)return ok({access_token:'first',user:user()});
  if(path==='admin/generate_link')return ok({...user(),hashed_token:'recovery'});
  if(path==='verify'&&body.token_hash==='recovery')return ok({access_token:'first',user:user()});
  if(path==='user')return opts.revoked?{ok:false,status:401}:ok(user());
  if(path==='factors'&&body.friendly_name==='NextNearby replacement'){newFactor=true;return ok({id:'new-factor',totp:{secret:'new-setup',qr_code:'qr'}})}
  if(path==='factors/new-factor'&&init.method==='DELETE'){assert.equal(newVerified,false);newFactor=false;return {ok:true,status:204};}
  if(path==='factors/new-factor/challenge')return ok({id:'new-challenge'});
  if(path==='factors/new-factor/verify'&&body.code==='654321'&&body.challenge_id==='new-challenge'){
   newVerified=true;const claims={aal:'aal2',sub:'expected',exp:Math.floor(t/1000)+3600};
   return ok({access_token:'a.'+Buffer.from(JSON.stringify(claims)).toString('base64url')+'.b'});
  }
  if(path==='factors/factor'&&init.method==='DELETE'){
   assert.ok(newVerified);if(opts.deleteFails)return {ok:false};oldRemoved=true;return {ok:true,status:204};
  }
  if(path==='factors')return ok({id:'factor',totp:{secret:'setup',qr_code:'qr'}});
  if(path==='factors/factor/challenge')return ok({id:'challenge'});
  if(path==='factors/factor/verify'&&body.challenge_id==='challenge'&&body.code==='123456'){
   enrolled=true;
   const claims={aal:opts.low?'aal1':'aal2',sub:'expected',exp:Math.floor(t/1000)+3600};
   return ok({access_token:'a.'+Buffer.from(JSON.stringify(claims)).toString('base64url')+'.b'});
  }
  if(path.startsWith('logout'))return {ok:true,status:204};
  return {ok:false};
 }
 const service=ownerAuth({env,pin:sha('expected:'+email),emailHash:sha(email),now:()=>t,request});
 const headers=()=>({cookie,origin,authorization:'Bearer '+proof,'content-type':'application/json'});
 async function send(path,body={},custom={}){
  const req=Readable.from([Buffer.from(JSON.stringify(body))]);
  Object.assign(req,{url:'/auth/'+path,method:'POST',headers:{...headers(),...custom}});
  let status,data;
  const res={setHeader(k,v){if(k==='Set-Cookie'){
   assert.match(v,/; Path=\/; Secure; HttpOnly; SameSite=Strict;/);cookie=v.split(';')[0]
  }}};
  await service.route(req,res,(code,json)=>{status=code;data=JSON.parse(json)});
  if(data.csrf)proof=data.csrf;
  assert.ok(!JSON.stringify(data).includes(key)&&!JSON.stringify(data).includes(password));
  return {status,...data};
 }
 return {send,calls,headers,valid:(h=headers())=>service.valid({headers:h}),tick:x=>{t+=x},
  login:()=>send('login',{email,password}),verify:()=>send('verify',{code:'123456'})};
}
test('password and enrollment alone do not authorize. AAL2 rotates the challenge and enforces cookie, proof and origin',async()=>{
 const h=harness();const start=await h.login();
 assert.equal(start.setup.secret,'setup');assert.equal(start.material,undefined);
 const prior=h.headers();assert.equal(await h.valid(),false);
 assert.equal((await h.send('verify',{code:'999999'})).status,401);
 const response=await h.verify();assert.equal(response.stage,'active');assert.equal(response.material,vaultBytes(key));
 assert.equal(await h.valid(prior),false);assert.equal(await h.valid(),true);
 for(const change of [{cookie:''},{authorization:''},{origin:'https://example.org'}])assert.equal(await h.valid({...h.headers(),...change}),false);
 const old=h.headers();await h.send('logout');assert.equal(await h.valid(old),false);
 assert.ok(h.calls.includes('logout?scope=local'));
});
test('rejects unconfirmed, wrong identity, bad assurance and cross-site login',async()=>{
 for(const config of [{wrong:true},{unconfirmed:true}]){
  const h=harness(config);assert.equal((await h.login()).status,401);assert.equal(await h.valid(),false)
 }
 const h=harness({low:true,enrolled:true});assert.equal((await h.login()).setup,undefined);
 assert.equal((await h.verify()).status,401);assert.equal(await h.valid(),false);
 assert.equal((await h.send('login',{email,password},{origin:'https://example.org'})).status,403);
});
test('bounded login, recovery and OTP attempts',async()=>{
 const h=harness();
 for(let n=0;n<8;n++)assert.equal((await h.send('login',{email,password:'no'})).status,401);
 assert.equal((await h.login()).status,429);h.tick(301000);await h.login();
 for(let n=0;n<5;n++)await h.send('verify',{code:'999999'});
 assert.equal((await h.verify()).status,429);assert.equal(await h.valid(),false);
});
test('session timeout is enforced by server. Upstream revocation ends the local session',async()=>{
 const h=harness();await h.login();await h.verify();h.tick(899999);assert.equal(await h.valid(),true);
 h.tick(1);assert.equal(await h.valid(),false);
 const config={};const k=harness(config);await k.login();await k.verify();config.revoked=true;k.tick(31000);
 assert.equal(await k.valid(),false);
});
test('recovery requires legacy credential and existing factor, never grants report access',async()=>{
 const h=harness({enrolled:true});
 assert.equal((await h.send('recover',{email,key:'bad'})).status,401);assert.equal(h.calls.length,0);
 assert.equal((await h.send('recover',{email,key})).stage,'challenge');
 assert.equal((await h.send('reset',{password})).status,401);
 assert.equal((await h.verify()).stage,'reset');assert.equal(await h.valid(),false);
 assert.equal((await h.send('reset',{password:'short'})).status,400);
 assert.equal((await h.send('reset',{password:'12345678901234'})).status,400);
 assert.equal((await h.send('reset',{password})).stage,'changed');assert.ok(h.calls.includes('logout?scope=global'));
 assert.equal((await h.send('reset',{password})).status,401);
 const k=harness();assert.equal((await k.send('recover',{email,key})).status,401);assert.ok(!k.calls.includes('factors'));
});
test('legacy ciphertext decrypts identically after MFA. Password is never used to derive vault key',async()=>{
 const h=harness();const old=await h.send('legacy',{key});
 await h.login();const active=await h.verify();
 const raw=await webcrypto.subtle.digest('SHA-256',Buffer.from('NextNearby private office v1/'+key));
 const aes=bytes=>webcrypto.subtle.importKey('raw',bytes,'AES-GCM',false,['encrypt','decrypt']);
 const params={name:'AES-GCM',iv:randomBytes(12)};
 const encrypted=await webcrypto.subtle.encrypt(params,await aes(raw),Buffer.from('private fixture'));
 for(const r of [old,active]){
  const value=await webcrypto.subtle.decrypt(params,await aes(Buffer.from(r.material,'base64')),encrypted);
  assert.equal(Buffer.from(value).toString(),'private fixture')
 }
});

test('retiring key login keeps MFA recovery and vault material available',async()=>{
 for(const mode of ['disabled','invalid']){
  const h=harness({enrolled:true,mode});
  assert.equal((await h.send('legacy',{key})).status,401);
  assert.equal(await h.valid(),false);
  assert.equal((await h.send('recover',{email,key})).stage,'challenge');
  assert.equal(await h.valid(),false);
  const normal=harness({enrolled:true,mode});
  await normal.login();
  const active=await normal.verify();
  assert.equal(active.stage,'active');
  assert.equal(Buffer.from(active.material,'base64').length,32);
 }
});

test('a process restart rejects stale cookies and requires a fresh authenticated session',async()=>{
 const old=harness({enrolled:true});await old.login();await old.verify();
 const headers=old.headers();assert.equal(await old.valid(headers),true);
 const restarted=harness({enrolled:true});
 assert.equal(await restarted.valid(headers),false);
 assert.equal((await restarted.login()).stage,'challenge');
 assert.equal((await restarted.verify()).stage,'active');
 assert.equal(await restarted.valid(),true);
 assert.equal(await restarted.valid(headers),false);
 const current=restarted.headers();await restarted.send('logout');
 assert.equal(await restarted.valid(current),false);
 await restarted.login();await restarted.verify();assert.equal(await restarted.valid(),true);
});

test('unknown identities never reach the authentication provider',async()=>{
 const h=harness({enrolled:true});
 for(const candidate of ['unknown@example.invalid','',null,123]){
  assert.equal((await h.send('login',{email:candidate,password})).status,401);
 }
 assert.equal(h.calls.length,0);
 assert.equal(await h.valid(),false);
});
test('invalid verification input cannot reach the provider',async()=>{
 const h=harness({enrolled:true});await h.login();
 const calls=h.calls.length;
 for(const code of ['12345','1234567','123-456','123 456',123456,null]){
  assert.equal((await h.send('verify',{code})).status,401);
 }
 assert.equal(h.calls.length,calls);
 assert.equal(await h.valid(),false);
 assert.equal((await h.verify()).stage,'active');
});
test('expired verification challenge cannot grant access',async()=>{
 const h=harness({enrolled:true});await h.login();
 h.tick(300001);
 assert.equal((await h.verify()).status,401);
 assert.equal(await h.valid(),false);
 assert.equal((await h.login()).stage,'challenge');
 assert.equal((await h.verify()).stage,'active');
});

test('authenticator replacement requires an MFA session and both valid codes',async()=>{
 const h=harness({enrolled:true});
 assert.equal((await h.send('authenticator-start',{code:'123456'})).status,401);
 await h.login();await h.verify();
 assert.equal((await h.send('authenticator-start',{code:'999999'})).status,401);
 assert.equal((await h.send('authenticator-start',{code:'123456'})).setup.secret,'new-setup');
 assert.equal((await h.send('authenticator-finish',{code:'111111'})).status,401);
 assert.ok(!h.calls.includes('factors/factor'));
 assert.equal((await h.send('authenticator-finish',{code:'654321'})).stage,'authenticator-changed');
 assert.equal(await h.valid(),false);
});
test('authenticator replacement never claims success if old factor removal fails',async()=>{
 const h=harness({enrolled:true,deleteFails:true});await h.login();await h.verify();
 await h.send('authenticator-start',{code:'123456'});
 assert.equal((await h.send('authenticator-finish',{code:'654321'})).status,409);
 assert.equal(await h.valid(),true);
});
test('legacy owner access cannot enroll a replacement',async()=>{
 const h=harness({enrolled:true});await h.send('legacy',{key});
 assert.equal((await h.send('authenticator-start',{code:'123456'})).status,401);
 assert.ok(!h.calls.includes('factors'));
});

test('cancelled replacement can restart without removing the old factor',async()=>{
 const h=harness({enrolled:true});await h.login();await h.verify();
 await h.send('authenticator-start',{code:'123456'});
 assert.equal((await h.send('authenticator-cancel')).stage,'cancelled');
 assert.equal((await h.send('authenticator-finish',{code:'654321'})).status,401);
 assert.equal((await h.send('authenticator-start',{code:'123456'})).setup.secret,'new-setup');
 assert.ok(!h.calls.includes('factors/factor'));
 assert.equal(await h.valid(),true);
});
test('successful replacement revokes other in-memory owner sessions',async()=>{
 const h=harness({enrolled:true});await h.login();await h.verify();const first=h.headers();
 await h.login();await h.verify();
 await h.send('authenticator-start',{code:'123456'});
 assert.equal((await h.send('authenticator-finish',{code:'654321'})).stage,'authenticator-changed');
 assert.equal(await h.valid(first),false);
 assert.ok(h.calls.includes('logout?scope=global'));
});


test('resume requires an existing MFA session, matching proof and trusted origin',async()=>{
 const h=harness();
 await h.login();
 assert.equal((await h.send('resume')).status,401);
 await h.verify();
 const valid=await h.send('resume');
 assert.equal(valid.status,200);
 assert.equal(valid.stage,'active');
 assert.equal(valid.material,vaultBytes(key));
 assert.equal(valid.idleUntil<=valid.expires,true);
 for(const headers of [{cookie:''},{authorization:''},{origin:'https://example.org'}]){
  assert.notEqual((await h.send('resume',{},headers)).status,200);
 }
 const original=h.headers();
 await h.send('logout');
 assert.equal((await h.send('resume',{},original)).status,401);
});
test('resume never extends the idle deadline or restores legacy access',async()=>{
 const h=harness();
 await h.login();await h.verify();
 const first=await h.send('resume');
 h.tick(60000);
 const second=await h.send('resume');
 assert.equal(second.idleUntil,first.idleUntil);
 assert.equal(second.expires,first.expires);
 h.tick(840000);
 assert.equal((await h.send('resume')).status,401);
 const legacy=harness();await legacy.send('legacy',{key});
 assert.equal((await legacy.send('resume')).status,401);
});
test('revoked upstream authorization cannot resume',async()=>{
 const config={};const h=harness(config);
 await h.login();await h.verify();
 config.revoked=true;h.tick(31000);
 assert.equal((await h.send('resume')).status,401);
});
