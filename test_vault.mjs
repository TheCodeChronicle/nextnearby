import assert from 'node:assert/strict';
import {sync} from './traffic/vault.mjs';
const env={NN_SUPABASE_URL:'https://abcdefghijklmnopqrst.supabase.co',NN_SUPABASE_SECRET:'sb_secret_'+'x'.repeat(20)};
const payload=JSON.stringify({version:1,iv:'aa'.repeat(12),data:'bb'.repeat(40)});
let database=null;
async function request(url,opt){
 assert.equal(opt.redirect,'error');
 assert.equal(opt.headers.apikey,env.NN_SUPABASE_SECRET);
 assert(!url.includes('sb_secret'));
 const json=data=>Response.json(data);
 if(!opt.method)return json(database?[database]:[]);
 if(opt.method==='POST'&&database)return new Response(null,{status:409});
 if(opt.method==='PATCH'&&!url.includes('revision=eq.'+database.revision+'&'))return json([]);
 database=JSON.parse(opt.body);
 return json([{revision:database.revision}])
}
const send=x=>sync(x,env,request);
assert.equal((await sync({op:'read'},{}))[0],503);
assert.deepEqual(await send({op:'read'}),[200,{revision:null}]);
assert.equal((await send({op:'save',base:null,payload:'plain'}))[0],400);
const first={op:'save',base:null,payload};
const [code,{revision}]=await send(first);assert.equal(code,200);
assert.equal((await send(first))[0],409);
assert.equal((await send({op:'read'}))[1].payload,payload);
assert.equal((await send({...first,base:revision}))[0],200);
assert.equal((await send({...first,base:revision}))[0],409);
console.log('PASS simulated provider, encrypted-only storage and concurrent write protection');
