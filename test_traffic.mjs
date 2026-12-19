import {readFileSync} from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {randomBytes} from 'node:crypto';
import {once} from 'node:events';
const token=randomBytes(32).toString('hex'), port=19322, base='http://127.0.0.1:'+port;
const child=spawn(process.execPath,['traffic/server.mjs'],{env:{...process.env,PORT:port,REPORT_KEY:token}});
try{
 for(let i=0;i<40;i++){try{if((await fetch(base+'/health')).ok)break}catch{}await new Promise(r=>setTimeout(r,50))}
 const origin='https://thecodechronicle.github.io',handlers={},events=[];
 const on=(name,handler)=>handlers[name]=handler;
 let clock=0;
 const opt={getItem:k=>k==='nn-analytics-v1'?'9999999999999':null,setItem:()=>{throw Error()}};
 const context={localStorage:opt,window:{addEventListener:on},navigator:{},URL,location:{href:origin+'/wake-watch/clayton/?private=hidden'},document:{referrer:'https://example.org/private?secret=yes',visibilityState:'visible',addEventListener:on},performance:{now:()=>clock,getEntriesByType:()=>[]},fetch:async(url,options)=>{assert.equal(options.referrerPolicy,'no-referrer');events.push(options.body)}};
 const script=readFileSync('docs/traffic.js','utf8');
 vm.runInNewContext(script,context);
 handlers.pageshow({persisted:false});
 for(const href of ['https://example.net/path?q=secret',origin+'/wake-watch/map/',origin+'/wake-watch/saved/','mailto:private@example.com'])handlers.click({target:{closest:()=>({href})},isTrusted:true,button:0});
 clock=12000;handlers.pagehide();handlers.pageshow({persisted:true});
 assert.deepEqual(events.map(e=>JSON.parse(e).event),['view','entry','outbound','internal','leave','view']);
 assert(!/private|secret|hidden/.test(events.join('')));
 for(const raw of events)assert.equal((await fetch(base+'/event',{method:'POST',headers:{origin},body:raw})).status,204);
 for(const body of ['bad','{"event":"view","page":"home","via":"entry"}','{"event":"view","page":"admin","via":"entry"}','{"event":"outbound","page":"home","via":"a.org/private"}'])assert.equal((await fetch(base+'/event',{method:'POST',headers:{origin},body})).status,400);
 assert.equal((await fetch(base+'/event',{method:'POST',body:events[0]})).status,403);
 assert.equal((await fetch(base+'/report',{method:'POST'})).status,401);
 assert.equal((await fetch(base+'/check',{method:'POST',headers:{origin:'https://nextnearby.onrender.com'},body:'check'})).status,204);
 assert.equal((await fetch(base+'/check',{method:'POST',headers:{origin:'https://elsewhere.onrender.com'},body:'check'})).status,403);
 const data=await (await fetch(base+'/report',{method:'POST',headers:{authorization:'Bearer '+token}})).json();
 assert.equal(data.rows.length,6);
 assert(data.rows.every(r=>r[0].length===13));
 const id=Object.keys(data.listings)[0];
 for(const event of [{event:'outbound',page:'business-verification',via:'example.org',screen:'small',item:id},{event:'town',page:'map',via:'clayton',screen:'medium'}]){
  assert.equal((await fetch(base+'/event',{method:'POST',headers:{origin},body:JSON.stringify({...event,consent:1})})).status,204);
 }
 const next=await (await fetch(base+'/report',{method:'POST',headers:{authorization:'Bearer '+token}})).json();
 assert(next.rows.some(r=>r[5]==='small'&&r[6]===id));
 assert(next.rows.some(r=>r[1]==='town'&&r[3]==='clayton'));
 for(const ctx of [{localStorage:{getItem:()=>null}},{localStorage:{getItem:()=> '1'}},{navigator:{doNotTrack:'1'}},{navigator:{globalPrivacyControl:true}},{location:{href:origin+'/wake-watch/saved/'}}])vm.runInNewContext(script,{...context,window:{addEventListener:on},...ctx});
 assert.equal(events.length,6);
 let day='';
 const seen={getItem:k=>k==='nn-analytics-v1'?'9999999999999':day,setItem:(k,d)=>{day=d}};
 for(let i=0;i<2;i++)vm.runInNewContext(script,{...context,localStorage:seen,window:{addEventListener:on}});
 assert.equal(events.filter(x=>JSON.parse(x).event==='browser').length,1);
 assert.equal(JSON.parse(events.find(x=>JSON.parse(x).event==='browser')).via,'first');
 day='2025-01-01';vm.runInNewContext(script,{...context,localStorage:seen,window:{addEventListener:on}});
 const raw=events.filter(x=>JSON.parse(x).event==='browser').at(-1);
 assert.equal(JSON.parse(raw).via,'returning');assert(!raw.includes(day));
 assert.equal((await fetch(base+'/event',{method:'POST',headers:{origin,'cf-ipcountry':'US'},body:raw})).status,204);
 const report=await (await fetch(base+'/report',{method:'POST',headers:{authorization:'Bearer '+token}})).json();
 assert(report.rows.some(r=>r[1]==='browser'&&r[7]==='US'));
 console.log('PASS: traffic, privacy, history, validation and authenticated report');
}finally{child.kill()}
