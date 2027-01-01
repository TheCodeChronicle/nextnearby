import {test} from 'node:test';
import assert from 'node:assert/strict';
import {randomBytes} from 'node:crypto';
import {google,callback,ready,configurationIssues} from './google-oauth.mjs';
import {unseal,challenge} from './google-crypto.mjs';
function response(){return {headers:{},setHeader(k,v){this.headers[k]=v},writeHead(s,h){this.status=s;Object.assign(this.headers,h)},end(b){this.body=b?JSON.parse(b):null}}}
test('OAuth lifecycle using synthetic credentials and mocked external APIs',async t=>{
 const env={NN_SUPABASE_URL:'https://abcdefghijklmnopqrst.supabase.co',NN_SUPABASE_SECRET:'sb_secret_synthetic_test_only_123456',NN_GOOGLE_CLIENT_ID:'synthetic.apps.googleusercontent.com',NN_GOOGLE_CLIENT_SECRET:'synthetic-secret',NN_GOOGLE_TOKEN_KEY:randomBytes(32).toString('hex')};
 const saved=Object.fromEntries(Object.keys(env).map(k=>[k,process.env[k]]));
 Object.assign(process.env,env);
 t.after(()=>{for(const [k,v] of Object.entries(saved))if(v===undefined)delete process.env[k];else process.env[k]=v});
 assert.equal(ready({}),false);
 assert.equal(ready(),true);
 assert.deepEqual(configurationIssues({...env,NN_GOOGLE_CLIENT_ID:'  '+env.NN_GOOGLE_CLIENT_ID+'  ',NN_GOOGLE_CLIENT_SECRET:' '+env.NN_GOOGLE_CLIENT_SECRET+' '}),[]);
 assert.deepEqual(configurationIssues({...env,NN_GOOGLE_CLIENT_ID:'invalid'}),['NN_GOOGLE_CLIENT_ID']);
 assert.deepEqual(configurationIssues({...env,NN_GOOGLE_TOKEN_KEY:'invalid'}),['NN_GOOGLE_TOKEN_KEY']);
 assert.deepEqual(configurationIssues({...env,NN_GOOGLE_CLIENT_SECRET:'  '}),['NN_GOOGLE_CLIENT_SECRET']);
 let monitorRow=null,stored=null,authCalls=0,reports=0,verifier;
 const scope='https://www.googleapis.com/auth/webmasters.readonly';
 const json=(body,status=200)=>new Response(JSON.stringify(body),{status});
 t.mock.method(globalThis,'fetch',async(url,o)=>{
  assert.equal(o.redirect,'error');
  if(url.endsWith('/webmasters/v3/sites'))return json({siteEntry:[{siteUrl:'https://nextnearby.onrender.com/',permissionLevel:'siteOwner'}]});
  if(url.includes('/nn_seo_monitor')){if(o.method==='POST'){monitorRow=JSON.parse(o.body);return json({})}return json(monitorRow?[monitorRow]:[])}
  if(url.includes('/nn_seo_daily'))return json({},404);
  if(url.includes('.supabase.co/rest/v1/nn_google_token')){
   if(o.method==='GET')return json(stored?[{payload:stored}]:[]);
   if(o.method==='POST'){stored=JSON.parse(o.body).payload;return json({})}
   if(o.method==='DELETE'){stored=null;return json({})}
  }
  if(url==='https://oauth2.googleapis.com/token'){
   if(o.body.get('grant_type')==='authorization_code'){authCalls++;verifier=o.body.get('code_verifier');return json({access_token:'synthetic-access',refresh_token:'synthetic-refresh',scope})}
   assert.equal(o.body.get('refresh_token'),'synthetic-refresh');return json({access_token:'synthetic-access'});
  }
  if(url==='https://oauth2.googleapis.com/revoke')return json({});
  if(url.includes('/searchAnalytics/query')){reports++;assert.equal(o.headers.Authorization,'Bearer synthetic-access');return json({rows:[{keys:['sample'],clicks:JSON.parse(o.body).dimensions[0]==='page'?null:2,impressions:10,position:3}]})}
  if(url.includes('urlInspection/index:inspect'))return json({inspectionResult:{indexStatusResult:{verdict:'PASS'}}});
  if(url.endsWith('/sitemaps'))return json({sitemap:[]});
  if(url.includes('webmasters/v3/sites/'))return json({permissionLevel:'siteOwner'});
  throw Error('unexpected URL');
 });
 async function call(path){const res=response();await google({url:'/google/'+path,async *[Symbol.asyncIterator](){}},res);return res}
 let res=await call('connect');assert.equal(res.status,200);
 const u=new URL(res.body.url),state=u.searchParams.get('state'),cookie=res.headers['Set-Cookie'].split(';')[0];
 assert.equal(u.searchParams.get('scope'),scope);assert.equal(u.searchParams.get('code_challenge_method'),'S256');assert.match(res.headers['Set-Cookie'],/HttpOnly; SameSite=Lax/);
 async function cb(c){const res=response();await callback({url:'/google/callback?state='+state+'&code=fake',headers:{cookie:c}},res);return res}
 assert.match((await cb('')).headers.Location,/failed$/);assert.equal(authCalls,0);
 assert.match((await cb(cookie)).headers.Location,/connected$/);assert.equal(authCalls,1);
 assert.equal(challenge(verifier),u.searchParams.get('code_challenge'));
 assert.equal(unseal(stored,env),'synthetic-refresh');assert.ok(!JSON.stringify(stored).includes('synthetic-refresh'));
 assert.match((await cb(cookie)).headers.Location,/failed$/);assert.equal(authCalls,1);
 assert.equal((await call('status')).body.connected,true);
 assert.equal((await call('connect')).status,409);
 res=await call('report');assert.equal(res.status,200);assert.equal(res.body.report.dates[0].clicks,2);assert.equal(res.body.report.monitor.urls.length,6);assert.equal(res.body.report.monitor.permission,'siteOwner');assert.equal(unseal(stored,env),'synthetic-refresh');assert.equal(reports,4);
 assert.deepEqual(res.body.report.pages,[]);
 assert.equal(res.body.report.failures.pages,'unavailable');
 await call('report');assert.equal(reports,4);
 const collect=async()=>{
  const res=response();
  await google({url:'/google/history',async *[Symbol.asyncIterator](){yield '{"collect":true}'}},res);
  return res.status;
 };
 const attempts=await Promise.all([collect(),collect()]);
 assert.equal(attempts.filter(status=>status===409).length,1);

 assert.equal((await call('disconnect')).body.connected,false);assert.equal(stored,null);
 assert.equal((await call('status')).body.connected,false);
});
