import test from 'node:test';
import assert from 'node:assert/strict';
import {projectEvidence,durhamAgendaLinks} from './evidence-intelligence.mjs';
const record_source="https://services2.arcgis.com/G5vR3cOjh6g2Ed8E/arcgis/rest/services/Planning/FeatureServer/17/query?where=A_NUMBER%3D%27Z2500043%27";
const row={slug:'durham',record_source};
test('preserve repeat agenda dates, distinguish hearings from decisions',()=>{
 const html=projectEvidence(row,String);
 assert.match(html,/12082026-3639/);
 assert.match(html,/11102026-3605/);
 assert.match(html,/do not confirm/);
});
test('ignore other municipalities, annexations, unrelated hosts and ambiguous queries',()=>{
 for(const other of [{...row,slug:'apex'},...['BDG2500043','invalid'].map(k=>({...row,record_source:record_source.replace('Z2500043',k)})),{...row,record_source:record_source.replace('arcgis.com','example.org')},{...row,record_source:record_source+'&where=other'}])assert.equal(durhamAgendaLinks(other),'');
});

import {durhamTownEvidence} from './evidence-intelligence.mjs';
test('town case cards gain evidence once even without detail pages',()=>{
 const card='<article class="card nn-municipal-development"><div class="row"><span class="case">Z2500043</span></div><h3>902 Slater Road</h3>';
 const first=durhamTownEvidence(card,[row]);
 assert.match(first,/12082026-3639/);
 assert.equal(durhamTownEvidence(first,[row]),first);
 assert.equal(durhamTownEvidence(first,[]),card);
});

test('minutes stay attached to the reviewed meeting and case',()=>{
 const links=code=>durhamAgendaLinks({...row,record_source:record_source.replace('Z2500043',code)});
 assert.match(links('Z2500043'),/Minutes\/_11102026-3605.*Referred back to staff/);
 assert.doesNotMatch(links('Z2500043'),/Minutes\/_12082026/);
 assert.doesNotMatch(links('Z2600013'),/Minutes\//);
 assert.match(links('Z2500026'),/recommended approval.*Continued to a later meeting/);
 assert.match(links('Z2600034'),/recommend approval failed/);
 for(const id of ['Z2500024','Z2600011','Z2500035','Z2600009','Z2500017','Z2400033']){
  assert.match(links(id),/Outcome unverified/);
  assert.doesNotMatch(links(id),/Commission recommended approval/);
 }
});
