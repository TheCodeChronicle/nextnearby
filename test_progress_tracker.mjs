import {test} from 'node:test';import assert from 'node:assert/strict';import {progressRows,progressBody} from './progress-tracker.mjs';
const r={id:'a',name:'Shop',town:'Apex',slug:'apex',stage:'approved'};
const run=(m,h)=>progressRows([r],m,h,new Map([['a','project/a']]),'2026-12-20');
test('only explicit valid milestones, no future dates or inferred phases',()=>{const rows=run({a:{approved:'2026-11',completed:'2027-01',proposed:'bad'}},{});assert.equal(rows.length,1);assert.deepEqual(rows[0].dates,[['approved','2026-11']]);});
test('exact project status change only',()=>{const rows=run({}, {a:[{id:'b',date:'2026-12-19',event:'Recorded status changed'},{id:'a',date:'2026-12-18',event:'Recorded status changed',stage:'approved'}]});assert.equal(rows[0].change.date,'2026-12-18');});
test('unknown milestones do not create progress evidence',()=>assert.equal(run({},{}).length,0));
test('completion not treated as business opening',()=>assert.match(progressBody([],String),/completion does not confirm a business opening/));
