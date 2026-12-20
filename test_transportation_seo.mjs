import {test} from 'node:test';import assert from 'node:assert/strict';import {transportationPages} from './transportation-seo.mjs';
const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('"','&quot;');
const row={tip:'R-1',counties:['Wake','Harnett'],routes:['NC 55'],descriptions:['<unsafe>'],categories:[],years:['2028'],conflicts:[]};
const data={schema_version:1,checked_at:'2026-12-20',projects:[row,{...row,tip:'S-1',counties:['Statewide']}]};
test('county pages retain shared IDs without assigning statewide listings to counties',()=>{const p=transportationPages(data,['Wake','Harnett','Lee'],esc);assert.equal(p.length,2);assert.equal(p[0].count,1);assert.match(p[0].body,/&lt;unsafe>/);assert.match(p[1].body,/R-1/);assert.doesNotMatch(p[0].body,/S-1/);});
test('unknown counties and duplicates fail closed',()=>{assert.throws(()=>transportationPages(data,['Wake'],esc));assert.throws(()=>transportationPages({...data,projects:[row,row]},['Wake','Harnett'],esc));});
