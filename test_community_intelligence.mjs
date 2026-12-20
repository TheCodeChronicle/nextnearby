import {test} from 'node:test';
import assert from 'node:assert/strict';
import {communityMetrics,communityReport} from './community-intelligence.mjs';
const rows=[{id:'a',slug:'apex',group:'business',stage:'approved'},{id:'b',slug:'apex',group:'homes',stage:'proposed'},{id:'c',slug:'cary',group:'homes',stage:'approved'},{id:'d',slug:'apex',group:'other',stage:'unknown',date_conflict:true}];
const dates={a:{proposed:'2026-06',approved:'2026-11'},b:{proposed:'2026-12'},c:{approved:'2026-11'},d:{approved:'2026-10'}};
test('only local unique records and complete months count',()=>{const m=communityMetrics([...rows,rows[0]],dates,[],'apex','2026-12-20');assert.equal(m.total,3);assert.equal(m.dated,2);assert.equal(m.mix.business,1);assert.equal(m.buckets[0].month,'2026-06');assert.equal(m.buckets.at(-1).month,'2026-11');assert.equal(m.buckets.at(-1).approved,1);assert.equal(m.buckets.reduce((s,b)=>s+b.approved,0),1);});
test('observation counts exclude other towns and old or future events',()=>{const events=[{id:'a',slug:'apex',date:'2026-12-19',event:'Record added'},{id:'c',slug:'cary',date:'2026-12-19',event:'Record added'},{id:'a',slug:'apex',date:'2026-11-20',event:'Record added'},{id:'a',slug:'apex',date:'2026-12-21',event:'Record added'}];assert.equal(communityMetrics(rows,dates,events,'apex','2026-12-20').observations,1);});
test('empty reports explain limitations',()=>{const html=communityReport(communityMetrics([],{},[],'apex','2026-12-20'),String);assert.match(html,/No project stages published/);assert.match(html,/not construction volume/);});
