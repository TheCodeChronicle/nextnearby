import {test} from 'node:test';import assert from 'node:assert/strict';import {calendarRows,calendarBody} from './opening-calendar.mjs';
const r={id:'shop',name:'Shop',town:'Apex',status:'coming_soon',source:'https://example.com/',verified:'2026-12-19'};
const run=x=>calendarRows([x],[{id:'shop'}],'2026-12-20')[0];
test('verification is not a target date',()=>assert.equal(run(r).group,'undated'));
test('explicit date requires safe evidence and distinguishes expired targets',()=>{assert.equal(run({...r,expected_opening_date:'2027-01-01'}).group,'undated');assert.equal(run({...r,expected_opening_date:'2027-01-01',expected_opening_source:r.source}).group,'scheduled');assert.equal(run({...r,expected_opening_date:'2026-12-18',expected_opening_source:r.source}).group,'past');});
test('open and planning records are excluded',()=>{assert.equal(run({...r,status:'open'}),undefined);assert.equal(run({...r,status:'approved'}),undefined);});
test('invalid dates and unsafe sources rejected',()=>{assert.equal(run({...r,expected_opening_date:'2027-02-30',expected_opening_source:r.source}).target,null);assert.equal(run({...r,source:'javascript:alert(1)'}),undefined);});
