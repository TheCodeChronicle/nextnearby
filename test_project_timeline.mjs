import {test} from 'node:test';
import assert from 'node:assert/strict';
import {projectTimeline} from './project-timeline.mjs';
const opts={asOf:'2026-12-20',esc:x=>String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('"','&quot;')};
test('only documented past months and exact-ID observations render',()=>{
 const html=projectTimeline('a',{a:{proposed:'2026-03',completed:'2027-01',approved:'invalid'}},{a:[{id:'a',date:'2026-12-19',event:'Record added'},{id:'b',date:'2026-12-19',event:'Recorded status changed'},{id:'a',date:'2027-01-01',event:'Record added'}]},opts);
 assert.match(html,/March 2026/);assert.match(html,/2026-12-19/);assert.doesNotMatch(html,/2027-01|Recorded status changed|— Approval/);
});
test('missing history is explicit and never inferred',()=>{const html=projectTimeline('a',{}, {},opts);assert.match(html,/No reliable milestone dates/);assert.match(html,/No archived observations/);});
test('status observation text is escaped',()=>{const html=projectTimeline('a',{}, {a:[{id:'a',date:'2026-12-19',event:'Recorded status changed',previous_stage:'proposed',stage:'<img>'}]},opts);assert.match(html,/&lt;img>/);assert.doesNotMatch(html,/<img>/);});
