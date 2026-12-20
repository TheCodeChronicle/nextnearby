import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const ctx=vm.createContext({URL});
vm.runInContext(readFileSync(new URL('./docs/updates/updates.js',import.meta.url),'utf8'),ctx);
const rows=[{date:'2026-12-20',slug:'apex',town:'Apex',name:'Oak shops',event:'Record added',group:'business'},{date:'2026-12-14',slug:'apex',town:'Apex',name:'Oak shops',event:'Recorded status changed',group:'business'},{date:'2026-12-13',slug:'cary',town:'Cary',name:'Housing',event:'Record added',group:'homes'},{date:'2026-12-21',slug:'apex',town:'Apex',name:'Future',event:'Record added',group:'business'}];
const defaults={days:7,query:'',kind:'',group:'',town:'',following:false,towns:new Set()};
const filter=f=>ctx.digestFilter(rows,{...defaults,...f},'2026-12-20');
test('digest bounds are inclusive and exclude future observations',()=>{assert.equal(filter({}).length,2);assert.equal(filter({days:30}).length,3)});
test('digest supports combined community, search, stage-event and followed filters',()=>{assert.equal(filter({query:'oak apex',town:'apex',kind:'Record added',group:'business'}).length,1);assert.equal(filter({following:true}).length,0);assert.equal(filter({days:30,following:true,towns:new Set(['cary'])}).length,1)});
test('digest totals distinguish events from community counts',()=>{const t=ctx.digestTotals(filter({}));assert.equal(t.added,1);assert.equal(t.changed,1);assert.equal(t.communities,1)});

test('digest calendar date is stable in Eastern time at UTC midnight',()=>{assert.equal(ctx.digestToday(new Date('2026-12-20T02:00:00Z')),'2026-12-19');assert.equal(ctx.digestToday(new Date('2026-12-20T06:00:00Z')),'2026-12-20')});

test('group matching events by stable ID without merging similar names',()=>{
 const a={...rows[0],id:'a'.repeat(32)};
 const groups=ctx.projectGroups([a,{...a,event:'Recorded status changed'},{...a,id:'b'.repeat(32)}]);
 assert.equal(groups.length,2);assert.equal(groups[0].length,2);
});
test('only HTTPS sources without credentials',()=>{
 assert.equal(ctx.safeSource('https://example.org/a'),'https://example.org/a');
 for(const v of [null,'javascript:void(0)','https://user@example.org','/relative'])assert.equal(ctx.safeSource(v),null);
});
