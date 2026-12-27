import test from 'node:test';
import assert from 'node:assert/strict';
import {municipalCounts} from './municipal-execution.mjs';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const item={source:'cumberland-energov-plans',count:2,holds:{outside_priority_categories:1,unknown:'private'},fields:{stage:2,provisional_city:1,extra:'private'},id:'private'};
const result={conflicts:2,duplicate_groups:4,conflict_summary:[item]};
test('owner receives aggregate counts only',()=>{
 const d=municipalCounts(result);
 assert.equal(d.duplicate_rows,4);
 assert.ok(!JSON.stringify(d).includes('private'));
 const html=readFileSync(new URL('./dashboard.html',import.meta.url),'utf8');
 const fn=vm.runInNewContext('('+html.match(/function municipalBreakdown\(d\)\{[^]*?\n\}/)[0]+')');
 assert.match(fn(d),/Plans · 2 held.*stage \(2\).*postal city \(1\)/);
 assert.match(fn(d),/outside tracked categories/);
 assert.match(fn({}),/unavailable/);
});
test('inconsistent counts and unknown sources do not become zeros',()=>{
 for(const changes of [{conflicts:0},{conflict_summary:[item,item]},{conflict_summary:[{...item,source:'unknown'}]},{duplicate_groups:-1}])
  assert.deepEqual(municipalCounts({...result,...changes}),{});
 assert.equal(municipalCounts({conflicts:0,duplicate_groups:0,conflict_summary:[]}).conflicts,0);
});
