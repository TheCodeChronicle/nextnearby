import {test} from 'node:test';import assert from 'node:assert/strict';import {townPulse,pulseBody} from './town-pulse.mjs';
const row={slug:'apex',name:'Shop',date:'2026-12-20',event:'Record added',id:'1'};
const run=(events,records=[])=>townPulse({slug:'apex',town:'Apex',records,events,today:'2026-12-20'});
test('deduplicate local observations and compare equal periods',()=>{const p=run([row,row,{...row,date:'2026-11-20'},{...row,date:'2026-12-21'},{...row,slug:'cary'}]);assert.equal(p.recent.length,1);assert.equal(p.previous,1);});
test('business listing groups remain separate and local',()=>{const p=run([], [{id:'a',label:'Shop',place:'Apex',status:'coming_soon'},{id:'b',label:'Shop',place:'Apex',status:'announced'},{id:'c',place:'Cary',status:'open'}]);assert.equal(p.coming.length,1);assert.equal(p.announced.length,1);assert.equal(p.open.length,0);});
test('empty coverage is not described as no development',()=>assert.match(pulseBody(run([]),String),/does not mean no development occurred/));
