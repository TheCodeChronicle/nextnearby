import {test} from 'node:test';import assert from 'node:assert/strict';import {sharedProjects,sharedCard} from './regional-projects.mjs';
const towns={wade:'Wade',godwin:'Godwin',falcon:'Falcon'};
const r={id:'test-project',name:'Shared sewer',status:'Design',area:'Cumberland County',details:'No construction confirmed',source:'https://example.org/',checked:'2026-12-20',communities:['wade','godwin','falcon']};
test('one shared record with three town links',()=>{assert.equal(sharedProjects([r,{name:'old'}],towns).length,1);assert.match(sharedCard(r,towns,String),/href="\/falcon\/"/);});
test('reject duplicate IDs, unknown towns and unsafe sources',()=>{for(const rows of [[r,r],[{...r,communities:['wade','unknown']}],[{...r,source:'javascript:alert(1)'}]])assert.throws(()=>sharedProjects(rows,towns));});
