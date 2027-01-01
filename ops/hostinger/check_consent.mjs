// Run only against trusted release assets. All browser requests are captured locally.
import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';
import assert from 'node:assert/strict';
const source=readFileSync(process.argv[2],'utf8');
for(const path of ['/','/apex/','/es/apex/']){
 for(const mode of ['accepted','rejected','expired','gpc','dnt']){
  const calls=[],handlers={},on=(key,fn)=>handlers[key]=fn;
  const choice=mode==='rejected'?'0':mode==='expired'?'1':'9999999999999';
  let clock=0;
  const origin='https://explorenextnearby.com';
  const context={
   location:{origin,href:origin+path+'?private=hidden'},URL,
   document:{addEventListener:on,visibilityState:'visible',referrer:''},
   navigator:{globalPrivacyControl:mode==='gpc',doNotTrack:mode==='dnt'?'1':'0'},
   window:{addEventListener:on,innerWidth:390},
   performance:{now:()=>clock,getEntriesByType:()=>[]},
   localStorage:{getItem:k=>k==='nn-analytics-v1'?choice:null,setItem(){},removeItem(){}},
   fetch:async(url,options)=>calls.push({url,...options})
  };
  runInNewContext(source,context,{timeout:2000});
  handlers.pageshow({persisted:false});
  clock=12000;
  handlers.pagehide();
  assert.deepEqual(calls.map(c=>JSON.parse(c.body).event),mode==='accepted'?['view','browser','entry','leave']:[]);
  for(const c of calls){
   assert.equal(c.url,'https://owner.explorenextnearby.com/event');
   assert.equal(c.credentials,'omit');
   assert.equal(c.referrerPolicy,'no-referrer');
   assert(!c.body.includes('hidden'));
   assert.equal(JSON.parse(c.body).consent,1);
  }
 }
}
console.log('15 release consent checks passed without sending events');
