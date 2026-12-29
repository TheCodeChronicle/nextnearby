import {test} from 'node:test';
import assert from 'node:assert/strict';
import {randomBytes} from 'node:crypto';
import {seal,unseal} from './google-crypto.mjs';
import {google,callback} from './google-oauth.mjs';

test('only a rejected grant can be replaced, after proving property access',async t=>{
 const env={NN_GOOGLE_TOKEN_KEY:randomBytes(32).toString('hex'),NN_SUPABASE_URL:'https://exampletest.supabase.co',NN_SUPABASE_SECRET:'sb_secret_'+randomBytes(16).toString('hex'),NN_GOOGLE_CLIENT_ID:'test.apps.googleusercontent.com',NN_GOOGLE_CLIENT_SECRET:'test'};
 const old={...process.env};
 Object.assign(process.env,env);
 t.after(()=>{for(const key of Object.keys(env))if(old[key]===undefined)delete process.env[key];else process.env[key]=old[key]});
 let saved=seal('old'),writes=0,reason='temporary',allowed=false;
 const json=(data,status=200)=>Response.json(data,{status});
 t.mock.method(globalThis,'fetch',async(url,opts)=>{
  if(url.endsWith('/webmasters/v3/sites'))return json({siteEntry:[{siteUrl:'https://nextnearby.onrender.com/',permissionLevel:allowed?'siteOwner':'siteUnverifiedUser'}]});
  if(url.includes('/nn_google_token')){
   if(opts.method==='GET')return json([{payload:saved}]);
   assert.equal(opts.method,'POST');writes++;saved=JSON.parse(opts.body).payload;return json({});
  }
  if(url.includes('/nn_seo_monitor'))return json([{summary:{checked:'2026-12-26T12:00:00Z'}}]);
  if(url.includes('/webmasters/v3/sites/'))return json({siteUrl:'https://nextnearby.onrender.com/',permissionLevel:allowed?'siteOwner':'siteUnverifiedUser'});
  assert.equal(url,'https://oauth2.googleapis.com/token');
  if(opts.body.get('grant_type')==='refresh_token')return json({error:reason,error_description:'never echo this'},400);
  return json({refresh_token:'replacement',access_token:'test',scope:'https://www.googleapis.com/auth/webmasters.readonly'});
 });
 async function call(path,state){
  const req={url:'/google/'+path,async *[Symbol.asyncIterator](){},headers:{cookie:'nn_google_state='+state}};
  const res={writeHead(status,headers){this.status=status;this.headers=headers},setHeader(){},end(s){this.data=s&&JSON.parse(s)}};
  if(state)await callback(req,res);else await google(req,res);
  return res;
 }
 assert.equal((await call('connect')).status,409);
 assert.ok(!(await call('report')).data.renew);
 assert.equal((await call('connect')).status,409);
 reason='invalid_grant';
 const failure=await call('report');
 assert.deepEqual(failure.data,{renew:true,lastCheck:'2026-12-26T12:00:00.000Z'});
 assert.equal((await call('status')).data.renew,true);
 for(allowed of [false,true]){
  const state=new URL((await call('connect')).data.url).searchParams.get('state');
  const response=await call('callback?code=test&state='+state,state);
  assert.equal(response.headers.Location,'/dashboard.html?google='+(allowed?'connected':'failed'));
  assert.equal(writes,allowed?1:0);
  assert.equal(unseal(saved),allowed?'replacement':'old');
 }
 assert.equal((await call('status')).data.renew,false);
 assert.equal((await call('connect')).status,409);
});
