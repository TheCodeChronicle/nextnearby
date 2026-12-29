import test from 'node:test';
import assert from 'node:assert/strict';
import {createHash,generateKeyPairSync,sign} from 'node:crypto';
import {Readable} from 'node:stream';
import {researchSync} from './research-sync.mjs';

const {publicKey,privateKey}=generateKeyPairSync('rsa',{modulusLength:2048});
const jwk={...publicKey.export({format:'jwk'}),kid:'k'};
const now=()=>1_800_000_000_000;
const env={NN_SUPABASE_URL:'https://db.invalid',NN_SUPABASE_SECRET:'test'};
const good={iss:'https://token.actions.githubusercontent.com',aud:'nextnearby-research-sync',exp:1_800_000_300,nbf:1_799_999_990,
 repository:'TheCodeChronicle/nextnearby',ref:'refs/heads/main',event_name:'schedule',
 workflow_ref:'TheCodeChronicle/nextnearby/.github/workflows/wayne-document-watch.yml@refs/heads/main'};
const payload={county:'wayne',publication_allowed:false,schema_version:1,report:{publication_allowed:false,records:[{claim_verified:false,manual_review:true}]}};
const enc=v=>Buffer.from(JSON.stringify(v)).toString('base64url');
function req({claims={},body=payload,sha,token}={}){
 const raw=Buffer.from(JSON.stringify(body));
 const input=enc({alg:'RS256',kid:'k'})+'.'+enc({...good,...claims});
 token??=input+'.'+sign('RSA-SHA256',Buffer.from(input),privateKey).toString('base64url');
 return Object.assign(Readable.from([raw]),{headers:{authorization:'Bearer '+token,'x-archive-sha256':sha??createHash('sha256').update(raw).digest('hex')}});
}
function handler(reply){
 const calls=[];
 const request=async(url,options)=>{
  if(url.endsWith('/jwks'))return Response.json({keys:[jwk]});
  calls.push(url);const p=JSON.parse(options.body);
  return reply?reply(p):Response.json({sha256:p.p_sha256,bytes:Buffer.byteLength(p.p_payload),status:'stored'});
 };
 return {handle:researchSync({env,request,now}),calls};
}
test('stores a valid archive',async()=>{
 const {handle,calls}=handler();
 assert.equal((await handle(req())).status,200);
 assert.equal(calls.length,1);
});
test('rejects wrong identity before any database call',async()=>{
 const {handle,calls}=handler();
 for(const claims of [{aud:'x'},{exp:1},{repository:'a/b'},{ref:'refs/heads/dev'},{workflow_ref:'other'},{event_name:'pull_request'}])
  assert.ok([401,403].includes((await handle(req({claims}))).status));
 assert.equal((await handle(req({token:enc({alg:'none',kid:'k'})+'.'+enc(good)+'.'}))).status,401);
 assert.equal(calls.length,0);
});
test('rejects altered or publishable content',async()=>{
 const {handle,calls}=handler();
 assert.equal((await handle(req({sha:'0'.repeat(64)}))).status,400);
 assert.equal((await handle(req({body:{...payload,publication_allowed:true}}))).status,400);
 assert.equal(calls.length,0);
});
test('reports missing function and bad readback',async()=>{
 assert.equal((await handler(()=>new Response('',{status:404})).handle(req())).status,503);
 assert.equal((await handler(()=>Response.json({status:'stored'})).handle(req())).status,502);
});

test('independent credential is scoped to new host and retains archive validation',async()=>{
 const key='a'.repeat(64), calls=[];
 const config={...env,NN_WAYNE_AUTH_MODE:'independent',NN_OWNER_ORIGIN:'https://owner.explorenextnearby.com',NN_WAYNE_SYNC_KEY:key};
 const request=async(url,opts)=>{calls.push(url);const p=JSON.parse(opts.body);return Response.json({sha256:p.p_sha256,bytes:Buffer.byteLength(p.p_payload),status:'stored'})};
 const handle=researchSync({env:config,request,now});
 assert.equal((await handle(req({token:'b'.repeat(64)}))).status,401);
 assert.equal((await handle(req({token:key,sha:'0'.repeat(64)}))).status,400);
 assert.equal((await handle(req({token:key,body:{...payload,publication_allowed:true}}))).status,400);
 assert.equal(calls.length,0);
 assert.equal((await handle(req({token:key}))).status,200);
 assert.equal(calls.length,1);
 for(const overrides of [{NN_OWNER_ORIGIN:'https://nextnearby-traffic.onrender.com'},{NN_WAYNE_SYNC_KEY:''},{NN_WAYNE_AUTH_MODE:'unknown'}]){
  const h=researchSync({env:{...config,...overrides},request,now});
  assert.equal((await h(req({token:key}))).status,503);
 }
 assert.equal(calls.length,1);
});
