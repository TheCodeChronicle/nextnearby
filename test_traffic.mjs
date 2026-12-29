import {readFileSync} from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {randomBytes} from 'node:crypto';
import {once} from 'node:events';
const token=randomBytes(32).toString('hex'), port=19322, base='http://127.0.0.1:'+port;
const child=spawn(process.execPath,['traffic/server.mjs'],{env:{...process.env,PORT:port,REPORT_KEY:token,NN_BASIC_ANALYTICS_COUNTRY:'US',NN_SUPABASE_URL:'',NN_SUPABASE_SECRET:''}});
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
 for(const ctx of [{localStorage:{getItem:()=> '0'}},{localStorage:{getItem:()=> '1'}},{navigator:{doNotTrack:'1'}},{navigator:{globalPrivacyControl:true}},{location:{href:origin+'/wake-watch/saved/'}}])vm.runInNewContext(script,{...context,window:{addEventListener:on},...ctx});
 assert.equal(events.length,6);
 // Fresh visitors receive a floating choice; saved choices never show it.
 for(const hasFooter of [false,true])for(const saved of [null,'0','1','9999999999999']){
  const appended=[],created=[];
  function element(tag){const el={tag,style:{},childNodes:[],append(...items){this.childNodes.push(...items)},setAttribute(){},remove(){this.removed=true}};created.push(el);return el}
  const dom={...context.document,createElement:element,
    querySelector(sel){return sel==='.nn-privacy-links'&&hasFooter?{}:null},
    body:{append(node){appended.push(node)}}};
  const payloads=[];let preference=saved;
  vm.runInNewContext(script,{...context,document:dom,window:{addEventListener:on},
    localStorage:{getItem:k=>k==='nn-analytics-v1'?preference:null,setItem(k,val){if(k==='nn-analytics-v1')preference=val},removeItem(){}},fetch:async(u,o)=>payloads.push(JSON.parse(o.body))});
  const banner=appended.find(n=>n.className==='nn-cookie-banner');
  assert.equal(!!banner,saved===null||saved==='1');
  if(!hasFooter)assert(appended[0].childNodes[0].href.endsWith('privacy/#preferences'));
  if(banner){
   assert.deepEqual(payloads,[]);
   const buttons=created.filter(n=>n.tag==='button');
   assert.equal(buttons.length,6);
   assert.equal(buttons[0].textContent,'Accept all');assert.equal(buttons[1].textContent,'Essential only');
   const before=payloads.length;
   buttons[2].onclick();
   assert(!banner.removed);
   assert.equal(created.find(n=>n.textContent==='Privacy preferences')?.tag,'h2');
   assert.equal(payloads.length,before);
   const toggle=created.find(n=>n.tag==='input');
   toggle.checked=hasFooter;
   buttons[3].onclick();
   assert(banner.removed);
   if(hasFooter){assert(Number(preference)>Date.now());assert(payloads.some(p=>p.consent===1&&!p.afterBasic));}
   else{assert.equal(preference,'0');assert.equal(payloads.length,0);}
  }
 }
 const minimal=[];
 const fresh={getItem:()=>null,setItem:()=>{throw Error('basic analytics must not write storage')}};
 const basicContext={...context,localStorage:fresh,window:{addEventListener:on},fetch:async(url,options)=>{assert.equal(options.credentials,'omit');assert.equal(options.referrerPolicy,'no-referrer');minimal.push(JSON.parse(options.body))}};
 vm.runInNewContext(script,basicContext);handlers.pageshow({persisted:false});handlers.pagehide();
 assert.equal(minimal.length,0);
 const legacyMinimal={event:'view',page:'clayton',aggregate:1};
 const headers={origin,'cf-ipcountry':'US'};
 const post=(payload,h=headers)=>fetch(base+'/event',{method:'POST',headers:h,body:JSON.stringify(payload)});
 assert.equal((await post({...legacyMinimal,screen:'small'})).status,400);
 assert.equal((await post({...legacyMinimal,event:'browser'})).status,400);
 assert.equal((await post(legacyMinimal,{origin})).status,204);
 assert.equal((await post(legacyMinimal,{origin,'cf-ipcountry':'GB'})).status,204);
 assert.equal((await post(legacyMinimal,{...headers,'sec-gpc':'1'})).status,400);
 assert.equal((await post(legacyMinimal,{...headers,dnt:'1'})).status,400);
 assert.equal((await post(legacyMinimal)).status,204);
 const followUp={event:'view',page:'radar',via:'entry',screen:'small',consent:1,afterBasic:1};
 for(const geo of ['US','GB']){
  const h={origin,'cf-ipcountry':geo};
  const minimalView={event:'view',page:'radar',aggregate:1};
  for(const event of geo==='US'?[followUp,minimalView]:[minimalView,followUp])
    assert.equal((await post(event,h)).status,204);
 }
 assert.equal((await post({...followUp,consent:0})).status,400);
 const basicReport=await (await fetch(base+'/report',{method:'POST',headers:{authorization:'Bearer '+token}})).json();
 assert.equal(basicReport.basicMode,'off');
 const radar=basicReport.rows.filter(r=>r[2]==='radar');
 assert.equal(radar.reduce((n,r)=>n+r[4],0),2);
 assert.equal(radar.filter(r=>r[3]==='aggregate').length,0);
 assert.equal(radar.filter(r=>r[3]==='entry'&&r[7]==='US').length,1);
 assert.equal(radar.filter(r=>r[3]==='entry'&&r[7]==='GB').length,1);
 const basicRows=basicReport.rows.filter(r=>r[3]==='aggregate'&&r[2]==='clayton');
 assert.equal(basicRows.length,0);
 for(const optout of ['0','1'])vm.runInNewContext(script,{...basicContext,window:{addEventListener:on},localStorage:{getItem:()=>optout}});
 vm.runInNewContext(script,{...basicContext,window:{addEventListener:on},navigator:{globalPrivacyControl:true}});
 vm.runInNewContext(script,{...basicContext,window:{addEventListener:on},navigator:{doNotTrack:'1'}});
 vm.runInNewContext(script,{...basicContext,window:{addEventListener:on},localStorage:{getItem:()=>{throw Error()}}});
 assert.equal(minimal.length,0);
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
 assert.equal(report.writes.stored,0);
 assert.equal(report.writes.unconfirmed,0);
 assert.equal(report.writes.temporary,report.rows.reduce((n,r)=>n+r[4],0));
 assert(report.rows.some(r=>r[1]==='browser'&&r[7]==='US'));
 for(const [path,page] of [['radar','radar'],['centers/hidden-center','center-detail'],['project/'+'a'.repeat(32),'project-detail'],['community-digest','community-digest'],['developments','developments'],['developments/private-name','development-detail'],['projects','projects'],['projects/retail/angier','project-category'],['project-index/angier','project-index'],['market','market'],['local','local'],['regional-projects','regional-projects'],['transportation','transportation'],['transportation/private-name','transportation-detail'],['commercial-properties','commercial-properties'],['real-estate','real-estate'],['advertise','advertise'],['announcement-leads','announcement-leads'],['county-leads/cumberland','county-leads/cumberland'],['county-leads/durham-region','county-leads/durham-region'],['county-leads/harnett-projects','county-leads/harnett-projects'],['county-leads/harnett','county-leads/harnett'],['county-leads/johnston','county-leads/johnston'],['county-leads/orange','county-leads/orange'],['county-leads/wake','county-leads/wake'],['county-leads/wilson','county-leads/wilson'],['nearby','nearby'],['regions/nc-asheville','regions/nc-asheville'],['regions/nc-charlotte','regions/nc-charlotte'],['regions/nc-mebane','regions/nc-mebane'],['regions/nc-triad','regions/nc-triad'],['regions/nc-wayne','regions/nc-wayne'],['regions/nc-wilmington','regions/nc-wilmington'],['research-leads','research-leads'],['source-health','source-health'],['saved',null],['submit-lead',null],['privacy',null],['project/private',null],['projects/one/two/three',null]]){
  const sent=[];
  const run=storage=>vm.runInNewContext(script,{...basicContext,window:{addEventListener:on},localStorage:storage,location:{href:'https://nextnearby.onrender.com/'+path+'/?private=query#secret'},fetch:async(u,o)=>sent.push(JSON.parse(o.body))});
  run({getItem:()=> '0'});
  assert.equal(sent.length,0);
  run(fresh);
  assert.deepEqual(sent,[]);
  run(opt);
  assert.deepEqual(sent.filter(p=>p.event==='view').map(p=>p.page),page?[page]:[]);
  if(page)assert(JSON.parse(readFileSync('traffic/pages.json')).includes(page));
 }
 console.log('PASS: traffic, privacy, history, validation and authenticated report');
}finally{child.kill()}

// Exercise mixed storage outcomes with all outbound server requests intercepted.
const fixture=`
let writes=0;
globalThis.fetch=async (url,opts)=>{
 const u=new URL(url);
 if(u.pathname.endsWith('/rpc/nn_increment_traffic'))return new Response(null,{status:++writes===1?204:503});
 if(u.pathname.endsWith('/rpc/nn_increment_traffic_once')){
  const key=JSON.parse(opts.body).p_key;
  if(key.endsWith('abe'))return Response.json(false);
  if(key.endsWith('abf'))return Response.json(true);
  return new Response(null,{status:503});
 }
 if(u.pathname.endsWith('/nn_traffic_hourly'))return Response.json([]);
 throw Error('Unexpected request in isolated test');
};
await import('./traffic/server.mjs');
`;
const mock=spawn(process.execPath,['--input-type=module','-e',fixture],{
 env:{PATH:process.env.PATH,PORT:19326,REPORT_KEY:token,NN_BASIC_ANALYTICS_COUNTRY:'US',
 NN_SUPABASE_URL:'https://isolatedtest01.supabase.co',NN_SUPABASE_SECRET:'sb_secret_'+randomBytes(20).toString('hex')}});
try{
 const host='http://127.0.0.1:19326';
 for(let i=0;i<50;i++){try{if((await fetch(host+'/health')).ok)break}catch{}await new Promise(r=>setTimeout(r,50))}
 for(const page of ['radar','center-detail']){
  const res=await fetch(host+'/event',{method:'POST',headers:{origin:'https://nextnearby.onrender.com','cf-ipcountry':'US'},body:JSON.stringify({event:'view',page,aggregate:1})});
  assert.equal(res.status,204);
 }
 // Same single-use key must never trigger a second increment, even after an
 // ambiguous database response. Separate legitimate events keep separate keys.
 const id='12345678-1234-4234-8234-123456789abc';
 const item={event:'view',page:'home',via:'entry',consent:1,eventKey:id};
 const post=item=>fetch(host+'/event',{method:'POST',headers:{origin:'https://nextnearby.onrender.com'},body:JSON.stringify(item)});
 const results=await Promise.all([post(item),post(item),post(item)]);
 assert(results.every(r=>r.status===204));
 assert.equal((await post({...item,eventKey:'invalid'})).status,400);
 assert.equal((await post({event:'view',page:'home',aggregate:1,eventKey:id})).status,400);
 assert.equal((await post({...item,eventKey:'12345678-1234-4234-8234-123456789abd'})).status,204);
 assert.equal((await post({...item,eventKey:'12345678-1234-4234-8234-123456789abe'})).status,204);
 assert.equal((await post({...item,eventKey:'12345678-1234-4234-8234-123456789abf'})).status,204);
 const snapshot=await (await fetch(host+'/report',{method:'POST',headers:{authorization:'Bearer '+token}})).json();
 assert.equal(snapshot.persistence,'durable');
 assert.equal(snapshot.writes.stored,1);
 assert.equal(snapshot.writes.duplicates,1);
 assert.equal(snapshot.writes.unconfirmed,2);
 assert.equal(snapshot.writes.temporary,0);
 assert(snapshot.writes.lastUnconfirmed);
 assert.deepEqual(snapshot.rows,[]);
 console.log('PASS: unconfirmed writes remain visible after a successful report read');
}finally{mock.kill()}
