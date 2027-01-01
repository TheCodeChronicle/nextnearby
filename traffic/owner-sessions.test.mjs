import {test} from 'node:test';
import assert from 'node:assert/strict';
import {randomBytes,createHash} from 'node:crypto';
import {Readable} from 'node:stream';
import {ownerAuth} from './owner-auth.mjs';

const origin='https://nextnearby-traffic.onrender.com';
const sha=x=>createHash('sha256').update(x).digest('hex');
const email='example@example.invalid',password=randomBytes(24).toString('hex');

// In-memory stand-ins for Supabase Auth and the PostgREST session table.
function world(){
 const w={t:Date.now(),rows:new Map(),down:false,revoked:false,logs:[],generation:0,blocked:null,userGate:null,failReset:false,denyCreate:false,failDelete:false};
 const env={NN_PERSISTENT_SESSIONS:'enabled',REPORT_KEY:randomBytes(40).toString('hex'),
  NN_SUPABASE_URL:'https://abcdefghijklmnopqrst.supabase.co',NN_SUPABASE_SECRET:'sb_secret_'+randomBytes(18).toString('hex')};
 const user={id:'expected',email,email_confirmed_at:'x',factors:[{id:'factor',factor_type:'totp',status:'verified'}]};
 const ok=x=>({ok:true,status:200,json:async()=>x});
 async function request(url,init){
  const u=new URL(url);
  if(u.pathname.startsWith('/rest/')){
   if(w.down)return {ok:false};
   const body=init.body&&JSON.parse(init.body);
   if(u.pathname.endsWith('/nn_owner_session_control'))return ok([{generation:w.generation,blocked_until:w.blocked}]);
   if(u.pathname.endsWith('/rpc/nn_owner_session_create')){
    if(w.denyCreate||body.p_generation!==w.generation||(w.blocked&&Date.parse(w.blocked)>w.t))return ok(false);
    for(const [id,r] of w.rows)if(Date.parse(r.until_at)<=w.t||Date.parse(r.hard_at)<=w.t)w.rows.delete(id);
    if(w.rows.size>=64||w.rows.has(body.p_id_hash))return ok(false);
    const row={id_hash:body.p_id_hash,sealed:body.p_sealed,until_at:body.p_until_at,hard_at:body.p_hard_at,checked_at:body.p_checked_at};
    w.rows.set(row.id_hash,row);return ok(true);
   }
   if(u.pathname.endsWith('/rpc/nn_owner_session_begin_reset')){
    if(w.blocked&&Date.parse(w.blocked)>w.t)return ok(null);
    w.generation++;w.blocked=new Date(w.t+600000).toISOString();w.rows.clear();return ok(w.generation);
   }
   if(u.pathname.endsWith('/rpc/nn_owner_session_finish_reset')){
    if(body.p_generation!==w.generation)return ok(false);
    w.blocked=null;return ok(true);
   }
   const match=r=>[...u.searchParams].every(([k,v])=>{
    if(k==='select')return true;
    if(v==='not.is.null')return r[k]!=null;
    const [op,...rest]=v.split('.'),x=rest.join('.');
    return op==='eq'?r[k]===x:op==='gt'?Date.parse(r[k])>Date.parse(x):Date.parse(r[k])<=Date.parse(x);
   });
   if(init.method==='POST')throw Error('unexpected direct insertion');
   if(init.method==='DELETE'&&w.failDelete)return {ok:false};
   const found=[...w.rows.values()].filter(match);
   if(init.method==='PATCH')found.forEach(r=>Object.assign(r,body));
   if(init.method==='DELETE')found.forEach(r=>w.rows.delete(r.id_hash));
   return ok(found.map(r=>({...r})));
  }
  const path=url.split('/auth/v1/')[1];
  w.logs.push(path);
  if(path==='token?grant_type=password')return ok({access_token:'first',user});
  if(path==='admin/generate_link')return ok({user,hashed_token:'recovery-fixture'});
  if(path==='verify')return ok({access_token:'first',user});
  if(path==='user'){
   if(init.method==='PUT')return w.failReset?{ok:false}:ok(user);
   if(w.userGate)await w.userGate();
   if(w.authDown)return {ok:false,status:503};
   return w.revoked?{ok:false,status:401}:ok(user);
  }
  if(path==='factors/factor/challenge')return ok({id:'challenge'});
  if(path==='factors/factor/verify'&&JSON.parse(init.body).code==='123456')return ok({access_token:'a.'+Buffer.from(JSON.stringify({aal:'aal2',sub:'expected',exp:Math.floor(w.t/1000)+3600})).toString('base64url')+'.b'});
  if(path.startsWith('logout'))return {ok:true,status:204};
  return {ok:false};
 }
 w.server=()=>ownerAuth({env,request,now:()=>w.t,pin:sha('expected:'+email),emailHash:sha(email)});
 w.env=env;
 return w;
}
function client(service){
 const c={cookie:'',proof:'',service};
 c.headers=()=>({cookie:c.cookie,origin,authorization:'Bearer '+c.proof,'content-type':'application/json'});
 c.send=async(path,body={})=>{
  const req=Readable.from([Buffer.from(JSON.stringify(body))]);
  Object.assign(req,{url:'/auth/'+path,method:'POST',headers:c.headers()});
  let status,data;
  await c.service.route(req,{setHeader:(k,v)=>{if(k==='Set-Cookie')c.cookie=v.split(';')[0]}},(s,j)=>{status=s;data=JSON.parse(j)});
  if(data.csrf)c.proof=data.csrf;
  return {status,...data};
 };
 c.valid=(h=c.headers())=>c.service.valid({headers:h});
 c.signIn=async()=>{await c.send('login',{email,password});return c.send('verify',{code:'123456'})};
 return c;
}
async function signedIn(){
 const w=world(),c=client(w.server());
 assert.equal((await c.signIn()).stage,'active');
 return {w,c,restart:()=>{c.service=w.server()}};
}

test('session survives restart; database holds no usable secret',async()=>{
 const {w,c,restart}=await signedIn();restart();
 assert.equal(await c.valid(),true);
 const dump=JSON.stringify([...w.rows.values()]);
 for(const secret of [c.proof,c.cookie.split('=')[1],'eyJ',w.env.REPORT_KEY])assert.ok(!dump.includes(secret));
 assert.equal(await c.valid({...c.headers(),authorization:'Bearer wrong'}),false);
 assert.equal(await c.valid({...c.headers(),origin:'https://example.org'}),false);
 assert.equal(await c.valid({...c.headers(),cookie:''}),false);
});
test('password-only challenge is never persisted',async()=>{
 const w=world(),c=client(w.server());
 assert.equal((await c.send('login',{email,password})).stage,'challenge');
 assert.equal(w.rows.size,0);assert.equal(await c.valid(),false);
});
test('idle and maximum lifetimes hold across restarts',async()=>{
 const a=await signedIn();a.w.t+=900000;a.restart();
 assert.equal(await a.c.valid(),false);assert.equal(a.w.rows.size,0);
 const b=await signedIn();
 for(let n=0;n<5;n++){b.w.t+=600000;b.restart();assert.equal((await b.c.send('touch')).status,200)}
 b.w.t+=300000;assert.equal(await b.c.valid(),false);
 assert.equal((await b.c.send('touch')).status,401);
});
test('logout revokes for every instance',async()=>{
 const {w,c}=await signedIn(),old=c.headers();
 const other=w.server();
 assert.equal((await c.send('logout')).status,200);
 assert.equal(await other.valid({headers:old}),false);
 assert.equal(await c.valid(old),false);
});
test('storage outage fails closed and logout does not claim success',async()=>{
 const {w,c}=await signedIn();w.down=true;
 assert.equal(await c.valid(),false);
 assert.equal((await c.send('logout')).status,503);
 w.down=false;assert.equal(await c.valid(),true);
});
test('upstream revocation and key rotation end persisted sessions',async()=>{
 const a=await signedIn();a.w.revoked=true;a.w.t+=31000;a.restart();
 assert.equal(await a.c.valid(),false);assert.equal(a.w.rows.size,0);
 const b=await signedIn();b.w.env.REPORT_KEY=randomBytes(40).toString('hex');b.restart();
 assert.equal(await b.c.valid(),false);
});


test('legacy key-only login never persists or survives restart',async()=>{
 const w=world(),c=client(w.server());
 assert.equal((await c.send('legacy',{key:w.env.REPORT_KEY})).stage,'active');
 assert.equal(w.rows.size,0);assert.equal(await c.valid(),true);
 c.service=w.server();assert.equal(await c.valid(),false);
});
test('recovery challenge and reset proof are never persisted',async()=>{
 const w=world(),c=client(w.server());
 assert.equal((await c.send('recover',{email,key:w.env.REPORT_KEY})).stage,'challenge');
 assert.equal((await c.send('verify',{code:'123456'})).stage,'reset');
 assert.equal(w.rows.size,0);assert.equal(await c.valid(),false);
 c.service=w.server();assert.equal((await c.send('reset',{password})).status,401);
});
test('a database admission refusal never falls back to an active local session',async()=>{
 const w=world(),c=client(w.server());w.denyCreate=true;
 assert.equal((await c.signIn()).status,401);assert.equal(w.rows.size,0);assert.equal(await c.valid(),false);
});
test('the global admission cap holds across independent workers in the fixture',async()=>{
 const w=world();
 for(let i=0;i<64;i++)assert.equal((await client(w.server()).signIn()).stage,'active');
 assert.equal(w.rows.size,64);
 const extra=client(w.server());assert.equal((await extra.signIn()).status,401);assert.equal(await extra.valid(),false);
 assert.equal(w.rows.size,64);
 w.t+=900001;assert.equal((await client(w.server()).signIn()).stage,'active');assert.equal(w.rows.size,1);
});
test('logout during an awaited upstream check cannot recreate or reauthorize a session',async()=>{
 const {w,c}=await signedIn(),old=c.headers();w.t+=31000;
 let enter,release;const entered=new Promise(r=>{enter=r});const gate=new Promise(r=>{release=r});
 w.userGate=()=>{enter();return gate};
 const pending=w.server().valid({headers:old});await entered;
 assert.equal((await c.send('logout')).status,200);release();
 assert.equal(await pending,false);assert.equal(w.rows.size,0);
 assert.equal(await w.server().valid({headers:old}),false);
});
test('a failed durable deletion is not reported as successful logout',async()=>{
 const {w,c}=await signedIn();w.failDelete=true;
 assert.equal((await c.send('logout')).status,503);assert.equal(w.rows.size,1);
 w.failDelete=false;assert.equal((await c.send('logout')).status,200);assert.equal(w.rows.size,0);
});
test('password reset revokes persisted sessions and fences older pending MFA challenges',async()=>{
 const {w,c}=await signedIn(),old=c.headers();
 const pending=client(w.server());assert.equal((await pending.send('login',{email,password})).stage,'challenge');
 const recovery=client(w.server());assert.equal((await recovery.send('recover',{email,key:w.env.REPORT_KEY})).stage,'challenge');
 assert.equal((await recovery.send('verify',{code:'123456'})).stage,'reset');
 assert.equal((await recovery.send('reset',{password})).stage,'changed');
 assert.equal(w.rows.size,0);assert.equal(await w.server().valid({headers:old}),false);
 assert.equal((await pending.send('verify',{code:'123456'})).status,401);
 assert.equal(w.rows.size,0);assert.equal((await client(w.server()).signIn()).stage,'active');
});
test('interrupted password recovery keeps persisted admission fenced until bounded expiry',async()=>{
 const {w,c}=await signedIn(),old=c.headers();
 const recovery=client(w.server());await recovery.send('recover',{email,key:w.env.REPORT_KEY});await recovery.send('verify',{code:'123456'});
 w.failReset=true;assert.notEqual((await recovery.send('reset',{password})).status,200);
 assert.equal(w.rows.size,0);assert.equal(await w.server().valid({headers:old}),false);
 assert.equal((await client(w.server()).send('login',{email,password})).status,503);
 w.t+=600001;w.failReset=false;assert.equal((await client(w.server()).signIn()).stage,'active');
});
test('corrupt ciphertext and invalid deadline metadata fail closed',async()=>{
 const a=await signedIn();const row=[...a.w.rows.values()][0];row.sealed='broken';a.restart();assert.equal(await a.c.valid(),false);
 const b=await signedIn();[...b.w.rows.values()][0].hard_at=new Date(b.w.t+36000000).toISOString();b.restart();assert.equal(await b.c.valid(),false);
});

test('temporary upstream outage denies access without deleting a valid session',async()=>{
 const {w,c,restart}=await signedIn();w.t+=31000;w.authDown=true;restart();
 assert.equal(await c.valid(),false);assert.equal(w.rows.size,1);
 assert.equal((await c.send('touch')).status,503);
 assert.equal((await c.send('resume')).status,503);
 w.authDown=false;assert.equal((await c.send('resume')).status,200);
 assert.equal(await c.valid(),true);
});
test('temporary session storage outage returns 503 and permits recovery',async()=>{
 const {w,c}=await signedIn();w.down=true;
 assert.equal((await c.send('touch')).status,503);
 assert.equal((await c.send('resume')).status,503);
 w.down=false;assert.equal((await c.send('resume')).status,200);
});
