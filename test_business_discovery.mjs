import {test} from 'node:test';import assert from 'node:assert/strict';import {discoveryRows,discoveryBody} from './business-discovery.mjs';
const row={id:'test',name:'Test',town:'Apex',status:'open',source:'https://example.com/',verified:'2026-12-19'};
const run=r=>discoveryRows([r],[{id:'test'}],'2026-12-20')[0];
test('verification date never qualifies as recent opening',()=>{assert.equal(run(row).group,'open');assert.equal(run({...row,opening_date:'2026-12-18'}).group,'open');assert.equal(run({...row,opening_date:'2026-12-18',opening_date_source:'https://example.com/news'}).group,'recent');});
test('future and invalid dates rejected and announced not treated as open',()=>{assert.equal(run({...row,opening_date:'2026-12-21',opening_date_source:row.source}).opened,null);assert.equal(run({...row,status:'announced'}).group,'announced');assert.equal(run({...row,verified:'2026-02-30'}).checked,null);});
test('unlinked records and unsafe sources excluded',()=>{assert.equal(discoveryRows([row],[],'2026-12-20').length,0);assert.equal(run({...row,source:'javascript:alert(1)'}),undefined);});
