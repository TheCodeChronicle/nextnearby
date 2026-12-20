import {mkdtempSync,writeFileSync,readFileSync,rmSync,cpSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {spawn} from 'node:child_process';
import assert from 'node:assert/strict';
import {randomBytes} from 'node:crypto';
const dir=mkdtempSync(join(tmpdir(),'partner-')),key=randomBytes(32).toString('hex');
let child;
try{
 cpSync('traffic',join(dir,'traffic'),{recursive:true,filter:p=>!p.includes('node_modules')&&!p.includes('.env')});
 const data=JSON.parse(readFileSync('traffic/partners.json'));
 data.placements=[{town:'angier',id:'demo',name:'Example',url:'https://example.com/'}];
 writeFileSync(join(dir,'traffic/partners.json'),JSON.stringify(data));
 const port=19286;
 child=spawn(process.execPath,['traffic/server.mjs'],{cwd:dir,env:{PORT:port,REPORT_KEY:key,STRIPE_TEST_SECRET:'sk_live_invalid'}});
 const api='http://127.0.0.1:'+port;
 for(let i=0;i<60;i++){try{if((await fetch(api+'/health')).ok)break}catch{}await new Promise(r=>setTimeout(r,50))}
 const post=(p,body,auth=false)=>fetch(api+p,{method:'POST',headers:{origin:'https://nextnearby.onrender.com',...(auth?{Authorization:'Bearer '+key}:{})},body:JSON.stringify(body)});
 assert.equal((await post('/vault',{})).status,401);
 assert.equal((await post('/vault',{},true)).status,503);
 assert.equal((await post('/town-health',{})).status,401);
 assert.equal((await post('/report',{})).status,401);
 assert.equal((await post('/sandbox',{})).status,401);
 assert.equal((await post('/sandbox',{},true)).status,503);
 const event={page:'angier',event:'sponsor_click',via:'demo',consent:1,screen:'small'};
 assert.equal((await post('/event',event)).status,400);
 event.sponsorConsent=1;
 assert.equal((await post('/event',{...event,page:'dunn'})).status,400);
 assert.equal((await post('/event',{...event,consent:0})).status,400);
 assert.equal((await post('/event',event)).status,204);
 assert.equal((await post('/event',{...event,event:'sponsor_display'})).status,204);
 const report=await (await post('/report',{},true)).json();
 assert.equal(report.partners.placements[0].id,'demo');
 assert.equal(report.rows.length,2);
 assert(report.rows.every(r=>r[5]==='unknown'&&r[7]==='unknown'&&r[3]==='demo'));
 console.log('PASS partner consent, town validation, limited dimensions, sandbox access and live key rejection');
}finally{child?.kill();rmSync(dir,{recursive:true,force:true})}
