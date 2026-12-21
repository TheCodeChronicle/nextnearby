import {test} from 'node:test';import assert from 'node:assert/strict';import {qualityReview} from './quality-review.mjs';
const base={name:'Dunkin',town:'Clayton',source:'https://example.com',verified:'2026-12-19',status:'open',location:'100 Main Street'};
test('separate chain addresses are not duplicates',()=>{const r=qualityReview([], [{...base,id:'a'},{...base,id:'b',location:'200 Main Street'}],[],'2026-12-20');assert.equal(r.total,0)});
test('same numbered address creates conservative duplicate and conflict signals',()=>{const r=qualityReview([], [{...base,id:'a'},{...base,id:'b',status:'proposed'}],[],'2026-12-20');assert.equal(r.counts.possible_duplicate_location,1);assert.equal(r.counts.possible_status_conflict,1)});
test('empty coverage and missing evidence are actionable not automatic edits',()=>{const r=qualityReview([{id:'x',town:'Apex',name:'Project'}],[],[{name:'Apex',records:1,businesses:0}],'2026-12-20');assert.equal(r.counts.coverage_gap,1);assert.equal(r.counts.missing_project_source,1)});

test('finds actual linked tenants even when registry project key differs from public hash',()=>{const b={...base,id:'tenant',project_key:'municipal-key'};const p={id:'hashed-id',town:'Clayton',name:'Center',stage:'under construction',record_source:'https://example.com',businesses:[{id:'tenant'}],date_conflict:true};const r=qualityReview([p],[b],[],'2026-12-20');assert.equal(r.counts.linked_status_review,1);assert.equal(r.counts.project_date_conflict,1);assert.equal(r.findings.find(x=>x.kind==='linked_status_review').ids[1],'hashed-id');});

test('date conflict carries original evidence without unsafe URLs',()=>{const good='https://example.com/case';const r=qualityReview([{id:'a',town:'A',name:'One',date_conflict:true,record_source:good},{id:'b',town:'B',name:'Two',date_conflict:true,record_source:'javascript:alert(1)'}],[],[],'2026-12-20');const findings=r.findings.filter(f=>f.kind==='project_date_conflict');assert.deepEqual(findings.find(f=>f.ids[0]==='a').sources,[good]);assert.deepEqual(findings.find(f=>f.ids[0]==='b').sources,[])});

test('date conflict identifies the actual reported milestone pair',()=>{const r=qualityReview([{id:'a',town:'A',name:'One',date_conflict:true,date_conflict_pairs:[{earlier_field:'proposed',earlier_date:'2026-07-23',later_field:'approved',later_date:'2025-10-29'}],record_source:'https://example.com'}],[],[],'2026-12-20');assert.match(r.findings.find(f=>f.kind==='project_date_conflict').detail,/Proposal 2026-07-23 follows Approval 2025-10-29/)});

test('a passed target prompts review only after midnight Eastern',()=>{
 const business={...base,id:'a',status:'announced',expected_opening_date:'2026-12-20',expected_opening_source:base.source};
 const check=asOf=>qualityReview([],[business],[],asOf).counts;
 assert.equal(check('2026-12-21T04:59:59Z').past_opening_target,undefined);
 assert.equal(check('2026-12-21T05:00:00Z').past_opening_target,1);
 assert.equal(business.status,'announced');
 business.expected_opening_date='2026-02-30';
 assert.equal(check('2026-12-21').unsupported_target,1);
});
