import {test} from 'node:test';import assert from 'node:assert/strict';import {dataHealth,recoveryOverview,townQuality} from './data-health.mjs';
test('counts source failures, review dates and project issues without inferring absence',()=>{const d=dataHealth({source:{sources:[{area:'Apex',status:'source_error'},{area:'Cary',status:'not_connected'}]},town:{checks:[{town:'apex',checked:'2026-12-01',broken:['/x']}]},registry:{businesses:[{town:'Apex',verified:'2026-08-01'}]},projects:[{town:'Apex',group:'homes',date_conflict:true},{town:'Cary',record_source:'https://example.org'}]},'2026-12-20T12:00:00Z');assert.equal(d.counts.source_error,1);assert.equal(d.summary.reviewDue,1);assert.equal(d.summary.missingSources,1);assert.equal(d.summary.dateConflicts,1);assert.equal(d.summary.staleTowns,1);assert.equal(d.summary.brokenLinks,1);assert.equal(d.areas[0].name,'Apex');});
test('invalid inputs fail rather than display fabricated zeros',()=>assert.throws(()=>dataHealth({source:{},town:{},registry:{},projects:[]},'2026-12-20')));

test('available county supplements do not count as direct municipal feeds',()=>{const d=dataHealth({source:{sources:[{area:'Apex',status:'not_connected',alternatives:[{status:'available'}]},{area:'Cary',status:'not_connected',alternatives:[{status:'source_error'}]}]},town:{checks:[]},registry:{businesses:[]},projects:[]},'2026-12-20T12:00:00Z');assert.equal(d.counts.not_connected,2);assert.equal(d.summary.countyBacked,1);assert.equal(d.summary.withoutAlternative,1);assert.equal(d.areas[0].name,'Cary');});

test('source queue prioritizes failures, missing direct feeds and empty sources without treating alternatives as repairs',()=>{const d=dataHealth({source:{sources:[{area:'A',source:'Agendas',status:'not_connected',alternatives:[{status:'available'}]},{area:'B',source:'Map',status:'empty_source'},{area:'C',source:'Agendas',status:'source_error'},{area:'D',source:'Map',status:'not_connected'},{area:'E',source:'Map',status:'available',last_success:'2026-12-01'},{area:'F',source:'Map',status:'available',last_success:'2026-12-20'}]},town:{checks:[]},registry:{businesses:[]},projects:[]},'2026-12-20T12:00:00Z');assert.deepEqual(d.sourceQueue.map(r=>r.area),['C','D','B','A','E']);assert.equal(d.sourceQueue[3].alternative,true);assert.equal(d.counts.not_connected,2);});

test('freshness flags missing, future and stale report dates without inventing source availability',()=>{const d=dataHealth({source:{generated:'2026-12-16',sources:[{status:'available',area:'A',checked:'2026-12-01'},{status:'available',area:'B',checked:'2026-12-21'},{status:'source_error',area:'C',access_denials:{'example.org':403}}]},town:{built:'2026-12-19',checks:[]},registry:{businesses:[]},projects:[]},'2026-12-20T12:00:00Z');assert.equal(d.freshness.sourceReportStale,true);assert.equal(d.freshness.townReportStale,false);assert.equal(d.freshness.availableWithoutCheck,1);assert.equal(d.freshness.availableStaleCheck,1);assert.match(d.sourceQueue[0].action,/Access limited/);assert.equal(d.counts.available,2);});

test('retained disputed records reach the owner repair queue',()=>{
 const d=dataHealth({source:{sources:[{area:'Morrisville',source:'Development map',status:'review',issues:['quantum park north',null]}]},projects:[],registry:{businesses:[]},town:{checks:[]}},'2026-12-21');
 assert.deepEqual(d.sourceQueue[0].issues,['quantum park north']);
 assert.equal(d.counts.review,1);
 assert.equal(d.counts.available,0);
});

test('coverage overview counts unique areas and urgent source tasks separately',()=>{
 const d=dataHealth({source:{sources:[{area:'A',source:'Agendas',status:'source_error'},{area:'A',source:'Map',status:'not_connected'},{area:'B',source:'Agendas',status:'available',last_success:'2026-12-20'},{area:'C',source:'Map',status:'empty_source'}]},town:{checks:[]},registry:{businesses:[]},projects:[]},'2026-12-20T12:00:00Z');
 assert.equal(d.coverageOverview.reportedAreas,3);
 assert.equal(d.coverageOverview.areasNeedingAttention,2);
 assert.equal(d.coverageOverview.reportedSources,4);
 assert.equal(d.coverageOverview.sourcesNeedingAttention,3);
 assert.equal(d.coverageOverview.highPriorityTasks,2);
});

test('recovery reports distinguish missing, invalid, fresh and stale observations',()=>{
 const now=Date.parse('2026-12-26T12:00:00Z');
 const report={schema_version:1,publication_allowed:false,checked_at:'2026-12-26T10:00:00Z',observed_unique_sources:3,last_observed_status_counts:{reachable:2,not_found:1},recovered_in_batch:1};
 const read=(d,t=now)=>recoveryOverview(JSON.stringify(d),t);
 assert.deepEqual(recoveryOverview(undefined,now),{status:'unavailable'});
 assert.deepEqual(recoveryOverview('invalid',now),{status:'unavailable'});
 const valid=read(report);
 assert.equal(valid.status,'available');assert.equal(valid.observedSources,3);
 assert.equal(valid.recoveredInBatch,1);assert.equal(valid.statuses.reachable,2);
 assert.equal(valid.publicationAllowed,false);assert.equal(valid.stale,false);
 assert.equal(read(report,now+72*3600000).stale,true);
 for(const invalid of [{publication_allowed:true},{schema_version:2},{observed_unique_sources:4},{recovered_in_batch:4},{checked_at:'2026-12-27T00:00:00Z'},{last_observed_status_counts:{reachable:-1,not_found:4}}]){
  assert.equal(read({...report,...invalid}).status,'unavailable');
 }
});
test('county totals leave the direct map open and separate from meeting coverage',()=>{
 const source={sources:[
  {area:'Stedman',source:'Development map',status:'not_connected',alternatives:[{status:'available',url:'../county-leads/cumberland/',label:'Permit totals'}]},
  {area:'Stedman',source:'Meeting agendas',status:'not_connected'},
  {area:'Stedman',source:'Meeting minutes index',status:'available'}
 ]};
 const result=dataHealth({source,town:{checks:[]},registry:{businesses:[]},projects:[]},'2026-12-27');
 assert.equal(result.counts.not_connected,2);
 assert.deepEqual(result.sourceQueue.map(x=>x.priority),[2,4]);
 assert.match(result.sourceQueue[1].action,/totals only/);
 assert.equal(result.sourceQueue[1].backups[0].url,(process.env.NN_PUBLIC_ORIGIN||'https://nextnearby.onrender.com')+'/county-leads/cumberland/');
});

test('townQuality handles complete evidence and unavailable map data',()=>{
 const asOf='2026-12-27T12:00:00Z';
 const projects=['business','homes','other'].map((group,i)=>({id:'p'+i,group,record_source:'https://example.org/'+i}));
 const sources=[{status:'available',last_success:'2026-12-26'}];
 const mapRecords=projects.map(p=>({id:p.id,coordinates:[35,-78]}));
 const full=townQuality(projects,sources,mapRecords,asOf);
 assert.equal(full.score,100);assert.equal(full.measured_weight,100);
 const missing=townQuality(projects,sources,null,asOf);
 assert.equal(missing.score,null);assert.equal(missing.measured_weight,90);assert.equal(missing.indicators.map_coverage,null);
 const unknown=townQuality(projects,[...sources,{status:'not_connected'}],mapRecords,asOf);
 assert.equal(unknown.score,null);assert.equal(unknown.indicators.source_health,null);
 const invalid=townQuality(projects,sources,[{id:'p0',coordinates:[100,-78]},{id:'p1',coordinates:[35,-78]},{id:'p1',coordinates:[35,-78]},{id:'unrelated',coordinates:[35,-78]}],asOf);
 assert.equal(invalid.indicators.map_coverage,33);
 assert.equal(townQuality([],[],[],asOf).score,null);
 assert.equal(townQuality(projects,[{status:'available',last_success:'2027-01-01'}],mapRecords,asOf).indicators.freshness,null);
});
test('data health attaches town-specific indicators without mixing municipal records',()=>{
 const projects=[{id:'one',town:'A',group:'homes',record_source:'https://example.org'},{id:'two',town:'B',group:'business',record_source:'invalid',date_conflict:true}];
 const d=dataHealth({source:{sources:[{area:'A',status:'available',last_success:'2026-12-26'},{area:'B',status:'source_error',last_success:'2026-11-01'}]},town:{checks:[]},registry:{businesses:[]},projects,mapRecords:[{id:'one',town:'A',coordinates:[35,-78]}]},'2026-12-27');
 const a=d.areas.find(x=>x.name==='A').coverageQuality,b=d.areas.find(x=>x.name==='B').coverageQuality;
 assert.equal(a.indicators.map_coverage,100);assert.equal(b.indicators.map_coverage,0);
 assert.equal(a.indicators.source_links,100);assert.equal(b.indicators.source_links,0);
 assert.equal(b.indicators.timeline_consistency,0);
});
