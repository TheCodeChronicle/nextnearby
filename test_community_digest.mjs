import {test} from 'node:test';import assert from 'node:assert/strict';import {digestRows,digestBody} from './community-digest.mjs';const r={name:'Shop',town:'Apex',slug:'apex',date:'2026-12-20',event:'Record added'};
test('digest excludes future dates, stale records and duplicates',()=>assert.equal(digestRows([r,r,{...r,date:'2026-12-21'},{...r,date:'2026-12-13'}],'2026-12-20').length,1));
test('30 day digest includes older observations',()=>assert.equal(digestRows([{...r,date:'2026-12-01'}],'2026-12-20',30).length,1));
test('digest labels dates as observations',()=>assert.match(digestBody([r],String),/not confirmed opening dates/));
