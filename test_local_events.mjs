import {test} from 'node:test';import assert from 'node:assert/strict';import {activeLocal,localEventsBody} from './local-events.mjs';
const towns={apex:'Apex'},r={id:'event-a',title:'Community event',town:'apex',kind:'event',start:'2026-12-21',end:'2026-12-21',checked:'2026-12-19',reviewed:true,source:'https://example.com/'};
test('reviewed future events only with public source and valid dates',()=>{assert.equal(activeLocal([r,r,{...r,id:'b',reviewed:false},{...r,id:'c',source:'javascript:alert(1)'}],'2026-12-20',towns).length,1)});
test('expired offers and future offers excluded',()=>{assert.equal(activeLocal([{...r,kind:'deal'},{...r,id:'b',kind:'deal',start:'2026-12-18',end:'2026-12-19'}],'2026-12-20',towns).length,0);assert.equal(activeLocal([{...r,kind:'deal',start:'2026-12-20'}],'2026-12-20',towns).length,1)});
test('empty inventory is transparent',()=>assert.match(localEventsBody([],towns,String),/No matching reviewed listings/));
