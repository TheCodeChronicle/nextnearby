import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const html=readFileSync(new URL('dashboard.html',import.meta.url),'utf8');
const summary=vm.runInNewContext('('+html.slice(html.indexOf('function storageSummary('),html.indexOf('function show(data,label')).trim()+')',{dayOf:r=>r[0]});
test('durable traffic remains visible even with fresh process counters',()=>{
 const rows=[['day','view','','',5],['day','leave','','',7],['day','view','','',2]];
 assert.match(summary(rows,{persistence:'durable',writes:{stored:0}}),/7 page views across 1 day/);
 assert.match(summary(rows,{persistence:'temporary'}),/unavailable/);
 assert.match(summary([],{persistence:'durable'}),/Coverage unknown/);
 assert.match(summary(rows,{persistence:'durable',truncated:true}),/Partial report/);
});
