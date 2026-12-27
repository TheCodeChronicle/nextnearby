import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
import {dataHealth} from './data-health.mjs';
const html=readFileSync(new URL('./dashboard.html',import.meta.url),'utf8');
const code=html.slice(html.indexOf('function metricRecords('),html.indexOf('function metricLink('));
const metricRecords=vm.runInNewContext(code+';metricRecords');
const d=dataHealth({source:{sources:[
 {area:'A',source:'Feed',status:'source_error'},
 {area:'A',source:'Maps',status:'not_connected'},
 {area:'B',source:'Maps',status:'not_connected',alternatives:[{status:'available'}]},
 {area:'C',source:'Feed',status:'available'}]},town:{checks:[]},registry:{businesses:[]},
 projects:[{id:'p1',town:'A',name:'X',record_source:'https://example.gov/x',date_conflict:true}]},'2026-12-27T12:00:00Z');
test('each count opens the matching records',()=>{
 const c=d.coverageOverview;
 for(const [label,n] of [['Urgent repair tasks',c.highPriorityTasks],['Sources needing attention',c.sourcesNeedingAttention],['Areas needing attention',c.areasNeedingAttention],
  ['Source errors',d.counts.source_error],['Sources not connected',d.counts.not_connected],['County backup available',d.summary.countyBacked],['No backup listed',d.summary.withoutAlternative],['Date conflicts',d.summary.dateConflicts]])
  assert.equal(metricRecords(d,label).length,n,label);
 assert.equal(metricRecords(d,'Reported sources').length,c.reportedSources);
 assert.equal(metricRecords(d,'Areas in source reports').length,c.reportedAreas);
 assert.equal(metricRecords(d,'Unknown'),null);
});
test('review notes never upgrade source health or replace conflicting dates',()=>{
 const report=dataHealth({source:{sources:[{area:'Zebulon',source:'Meeting agendas',status:'not_connected'}]},town:{checks:[]},registry:{businesses:[]},
 projects:[{id:'9c1efd01878a3803e0bbfec30630f92f',town:'Cary',name:'Walker Row',date_conflict:true}]},'2026-12-27T12:00:00Z');
 assert.equal(report.counts.available,0);
 assert.equal(report.coverageOverview.highPriorityTasks,1);
 assert.match(metricRecords(report,'Urgent repair tasks')[0].review.url,/23313799$/);
 assert.match(metricRecords(report,'Date conflicts')[0].review.note,/22-DP-7716/);
});
