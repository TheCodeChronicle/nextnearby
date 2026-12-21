import {test} from 'node:test';import assert from 'node:assert/strict';import vm from 'node:vm';import {readFileSync} from 'node:fs';
const ctx=vm.createContext({});vm.runInContext(readFileSync(new URL('./docs/community-feed.js',import.meta.url),'utf8'),ctx);
const row={date:'2026-12-20',name:'Oak shops',slug:'apex',town:'Apex',event:'Record added',group:'business',stage:'proposed'};
test('deduplicates observations and excludes future, stale and invalid records',()=>{const r=ctx.communityEvents([row,row,{...row,date:'2026-12-21'},{...row,date:'2026-11-20'},{...row,slug:'../private'}],'2026-12-20');assert.equal(r.length,1);});
test('followed communities and category combine without guessing location',()=>{const rows=[row,{...row,slug:'cary',town:'Cary',group:'homes'}];assert.equal(ctx.communityFilter(rows,{scope:'following',kind:'business',towns:new Set(['apex'])}).length,1);assert.equal(ctx.communityFilter(rows,{scope:'following',kind:'',towns:new Set()}).length,0);});
test('first visit is not labeled new and changed status creates a new observation',()=>{assert.equal(ctx.communityChanges([row],null).length,0);const seen=new Set([ctx.communityKey(row)]);assert.equal(ctx.communityChanges([row,{...row,event:'Recorded status changed',stage:'approved'}],seen).length,1);});
test('Eastern calendar handles UTC rollover',()=>assert.equal(ctx.communityToday(new Date('2026-12-20T02:00:00Z')),'2026-12-19'));

test('preview prioritizes unread changes, shares space and keeps projects distinct',()=>{
 const status={...row,event:'Recorded status changed',id:'a'};
 const rows=[{...row,id:'a'},status,{...row,id:'b'},{...row,id:'c',slug:'dunn'},{...row,id:'d'}];
 const result=ctx.previewRows(rows,new Set([ctx.communityKey(status)]));
 assert.equal(result.length,3);assert.equal(result[0],status);
 assert.equal(result[1].slug,'dunn');assert.equal(new Set(result.map(r=>r.id)).size,3);
});
test('visit, review and radar filters use independent baselines',()=>{
 const change={...row,event:'Recorded status changed',stage:'approved'};
 const rows=[change,row],previous=new Set([ctx.communityKey(row)]),reviewed=new Set([ctx.communityKey(change)]);
 assert.equal(ctx.activityRows(rows,'visit',null,null).length,0);
 for(const [mode,expected] of [['visit',change],['review',row],['added',row],['stage',change]]){
  const result=ctx.activityRows(rows,mode,previous,reviewed);
  assert.equal(result.length,1);assert.equal(result[0],expected);
 }
 assert.equal(rows.length,2);
});

import {radarRows} from './radar.mjs';
test('radar requires current stage, matching town and recent sourced evidence',()=>{
 const p={...row,id:'a'.repeat(32),record_source:'https://example.org/plan'};
 const run=(project,events)=>radarRows([project],events,'2026-12-21');
 assert.equal(run(p,[p,{...p,date:'2026-12-21'}])[0].date,'2026-12-21');
 for(const change of [{stage:'completed'},{slug:'dunn'},{record_source:'javascript:alert()'}])
  assert.equal(run({...p,...change},[p]).length,0);
 assert.equal(run(p,[{...p,date:'2026-10-01'}]).length,0);
});
