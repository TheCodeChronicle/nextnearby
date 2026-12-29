// Receives research archives from one GitHub workflow, authenticated by its OIDC token.
import {createHash,createPublicKey,verify,timingSafeEqual} from 'node:crypto';

const ISSUER='https://token.actions.githubusercontent.com';
const REPO='TheCodeChronicle/nextnearby';
const WORKFLOW=REPO+'/.github/workflows/wayne-document-watch.yml@refs/heads/main';
const MAX_BYTES=2_000_000;
const fail=status=>Object.assign(Error('rejected'),{status});

export function researchSync({env=process.env,request=fetch,now=Date.now}={}){
 let cache={at:0,keys:[]},minute=0,used=0,active=false;
 async function signingKey(kid){
  const age=now()-cache.at;
  if(age>3_600_000||(!cache.keys.some(k=>k.kid===kid)&&age>60_000)){
   const r=await request(ISSUER+'/.well-known/jwks',{redirect:'error',signal:AbortSignal.timeout(5000)});
   if(!r.ok)throw fail(503);
   cache={at:now(),keys:(await r.json()).keys};
  }
  const jwk=cache.keys.find(k=>k.kid===kid&&k.kty==='RSA');
  if(!jwk)throw fail(401);
  return createPublicKey({key:jwk,format:'jwk'});
 }
 async function authorize(header){
  if(typeof header!=='string'||header.length>8192||!header.startsWith('Bearer '))throw fail(401);
  if(env.NN_WAYNE_AUTH_MODE==='independent'){
   if(env.NN_OWNER_ORIGIN!=='https://owner.explorenextnearby.com')throw fail(503);
   const secret=env.NN_WAYNE_SYNC_KEY||'';
   if(!/^[a-f0-9]{64}$/.test(secret))throw fail(503);
   const hash=s=>createHash('sha256').update(s).digest();
   if(!timingSafeEqual(hash(header),hash('Bearer '+secret)))throw fail(401);
   return;
  }
  if(env.NN_WAYNE_AUTH_MODE&&env.NN_WAYNE_AUTH_MODE!=='github')throw fail(503);
  const parts=header.slice(7).split('.');
  if(parts.length!==3)throw fail(401);
  let head,claims;
  try{[head,claims]=parts.slice(0,2).map(p=>JSON.parse(Buffer.from(p,'base64url')))}catch{throw fail(401)}
  if(head?.alg!=='RS256')throw fail(401);
  const key=await signingKey(head.kid);
  if(!verify('RSA-SHA256',Buffer.from(parts[0]+'.'+parts[1]),key,Buffer.from(parts[2],'base64url')))throw fail(401);
  const t=now()/1000;
  if(claims?.iss!==ISSUER||claims.aud!=='nextnearby-research-sync'||!(claims.exp>t)||!(claims.nbf<=t+30))throw fail(401);
  if(claims.repository!==REPO||claims.ref!=='refs/heads/main'||claims.workflow_ref!==WORKFLOW||
     !['push','schedule','workflow_dispatch'].includes(claims.event_name))throw fail(403);
 }
 async function read(req){
  const chunks=[];let size=0;
  for await(const chunk of req){size+=chunk.length;if(size>MAX_BYTES)throw fail(413);chunks.push(chunk)}
  return Buffer.concat(chunks);
 }
 function check(raw,claimed){
  const sha=createHash('sha256').update(raw).digest('hex');
  if(sha!==claimed)throw fail(400);
  let text,body;
  try{text=new TextDecoder('utf-8',{fatal:true}).decode(raw);body=JSON.parse(text)}catch{throw fail(400)}
  const rows=body?.report?.records;
  if(body?.county!=='wayne'||body.schema_version!==1||body.publication_allowed!==false||
     body.report.publication_allowed!==false||!Array.isArray(rows)||
     rows.some(r=>r?.claim_verified!==false||r.manual_review!==true))throw fail(400);
  return {sha,text};
 }
 return async function handle(req){
  const minuteNow=Math.floor(now()/60000);
  if(minuteNow!==minute){minute=minuteNow;used=0}
  if(++used>20||active)return {status:429};
  active=true;
  try{
   await authorize(req.headers.authorization);
   if(!env.NN_SUPABASE_URL||!env.NN_SUPABASE_SECRET)return {status:503};
   const raw=await read(req);
   const {sha,text}=check(raw,req.headers['x-archive-sha256']);
   const r=await request(env.NN_SUPABASE_URL.replace(/\/$/,'')+'/rest/v1/rpc/nn_store_research_archive',{
    method:'POST',headers:{apikey:env.NN_SUPABASE_SECRET,'Content-Type':'application/json'},
    body:JSON.stringify({p_sha256:sha,p_payload:text}),redirect:'error',signal:AbortSignal.timeout(8000)});
   if(!r.ok)return {status:503};
   const stored=await r.json();
   if(stored?.sha256!==sha||stored.bytes!==raw.length||!['stored','duplicate'].includes(stored.status))return {status:502};
   return {status:200,body:{sha256:sha,bytes:raw.length,status:stored.status}};
  }catch(error){return {status:error.status||502}}
  finally{active=false}
 };
}
