import {test} from 'node:test';
import assert from 'node:assert/strict';
import cards from './docs/business-cards.js';
import {discoveryRows,discoveryBody} from './business-discovery.mjs';
import {calendarRows,calendarBody} from './opening-calendar.mjs';
const sample={id:'test',name:'A & B',town:'Apex',source:'https://example.org/',verified:'2026-12-19',status:'open'};
const markup=data=>discoveryBody(discoveryRows([data],[sample],'2026-12-20'),x=>x);
test('only dated opening evidence qualifies for a Recently opened card',()=>{
 const row={...sample,opening_date:'2026-12-18'};
 assert.match(markup(row),/Opening date unavailable/);
 const html=markup({...row,opening_date_source:sample.source});
 assert.match(html,/data-discovery-town="Apex"/);
 assert.match(html,/Opening date 2026-12-18/);
 assert.match(html,/>Recently opened<\/span>/);
 assert.match(html,/Opening date evidence/);
 assert.ok(html.indexOf('<details>')<html.indexOf('2026-12-19'));
});
test('past targets stay unconfirmed and use the published status',()=>{
 const row={...sample,status:'announced',expected_opening_date:'2026-12-10',expected_opening_source:sample.source};
 const html=calendarBody(calendarRows([row],[row],'2026-12-20'),x=>x);
 assert.match(html,/Target 2026-12-10 · unconfirmed/);
 assert.match(html,/data-phase="announced"/);
 assert.doesNotMatch(html,/Reported open/);
});
test('escape untrusted text and reject unsafe sources and IDs',()=>{
 const html=cards.card({...sample,name:'<img src=x>',location:'<iframe>',source:'javascript:alert(1)'});
 assert.doesNotMatch(html,/<img|<iframe|javascript:/);
 assert.throws(()=>cards.card({...sample,id:'../../'}));
 assert.notEqual(cards.card({...sample,category:'coffee'}),cards.card({...sample,category:'health'}));
});
