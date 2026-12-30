import {test} from 'node:test';
import assert from 'node:assert/strict';
import {scheduleWindow,scheduledImport} from './municipal-schedule.mjs';
const now=new Date('2026-12-24T12:30:00Z');
const success={status:200,result:{mode:'write',publication_allowed:false,candidates:585,confirmed:585}};
test('Eastern scheduling handles winter and summer',()=>{
 assert.deepEqual(scheduleWindow(now),{day:'2026-12-24',due:true});
 assert.equal(scheduleWindow(new Date('2026-12-24T12:29:00Z')).due,false);
 assert.equal(scheduleWindow(new Date('2026-07-24T11:30:00Z')).due,true);
 assert.equal(scheduleWindow(new Date('2026-07-24T11:29:00Z')).due,false);
});
test('disabled or unready scheduler cannot claim or execute',async()=>{
 const fail=()=>{throw Error('unexpected call')};
 for(const flags of [{enabled:false,ready:true},{enabled:true,ready:false}]){
  assert.equal((await scheduledImport({...flags,now,claim:fail,execute:fail,finish:fail})).status,'disabled');
 }
});
test('before daily window no claim occurs',async()=>{
 assert.equal((await scheduledImport({enabled:true,ready:true,now:new Date('2026-12-24T12:29:00Z')})).status,'not_due');
});
test('atomic daily claim prevents repeated execution',async()=>{
 const seen=new Set();let runs=0;const finished=[];
 const options={enabled:true,ready:true,now,claim:async day=>{if(seen.has(day))return false;seen.add(day);return true},execute:async()=>{runs++;return success},finish:async(day,status)=>finished.push({day,status})};
 const results=await Promise.all([scheduledImport(options),scheduledImport(options)]);
 assert.equal(runs,1);assert.equal(results.filter(r=>r.status==='success').length,1);assert.deepEqual(finished,[{day:'2026-12-24',status:'success'}]);
});
test('partial confirmation and execution failure record failure',async()=>{
 for(const execute of [async()=>({...success,result:{...success.result,confirmed:584}}),async()=>{throw Error('private error')}]) {
  let status;const r=await scheduledImport({enabled:true,ready:true,now,claim:async()=>true,execute,finish:async(_,s)=>{status=s}});
  assert.equal(r.status,'failed');assert.equal(status,'failed');
 }
});
test('independent service opens at 3 Eastern on both DST transitions',()=>{
 for(const [before,due] of [['2026-03-08T06:59Z','2026-03-08T07:00Z'],['2026-11-01T07:59Z','2026-11-01T08:00Z']]){
  assert.equal(scheduleWindow(new Date(before),true).due,false);
  assert.equal(scheduleWindow(new Date(due),true).due,true);
  assert.equal(scheduleWindow(new Date(due)).due,false);
 }
});
