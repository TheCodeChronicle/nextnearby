import {test} from 'node:test';
import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {setTimeout as delay} from 'node:timers/promises';
import {createServer} from 'node:net';
import {once} from 'node:events';

test('production origin and owner privacy without storing visitor data', async t=>{
 const socket=createServer().listen(0,'127.0.0.1');
 await once(socket,'listening');
 const port=socket.address().port;
 await new Promise(resolve=>socket.close(resolve));
 const domain='https://explorenextnearby.com';
 const worker=spawn(process.execPath,['traffic/server.mjs'],{env:{
  PORT:String(port),NN_PUBLIC_ORIGIN:domain,NN_OWNER_ORIGIN:'https://early-olivedrab-koala-24.hostingersite.com',
  NN_INDEPENDENT_SCHEDULER:'enabled'
 }});
 t.after(()=>worker.kill());
 const base='http://127.0.0.1:'+port;
 let home;
 for(let i=0;i<100&&!home;i++){
  try{home=await fetch(base)}catch{await delay(50)}
 }
 assert.ok(home);
 assert.match(home.headers.get('x-robots-tag'),/noindex/);
 for(const origin of [domain,'https://www.explorenextnearby.com',domain+'.example','http://explorenextnearby.com','https://nextnearby.onrender.com','null']){
  const expected=[domain,'https://www.explorenextnearby.com'].includes(origin);
  const response=await fetch(base+'/check',{method:'POST',headers:{origin},body:'check'});
  assert.equal(response.status,expected?204:403,origin);
  assert.equal(response.headers.get('access-control-allow-origin'),expected?origin:null);
  if(expected)assert.equal(response.headers.get('vary'),'Origin');
 }
 assert.equal((await fetch(base+'/check',{method:'POST',headers:{origin:domain,'Content-Type':'application/json'},body:'{}'})).status,403);
});
