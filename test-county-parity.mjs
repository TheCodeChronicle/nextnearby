import test from 'node:test';
import assert from 'node:assert/strict';
import {checkCountyPages} from './county-parity.mjs';
import {validateWayne} from './wayne-leads.mjs';
import {readFileSync} from 'node:fs';
test('shared towns appear once per county per language',()=>{
 const data={counties:Array.from({length:100},(_,i)=>'County '+i),municipalities:{'nc-shared':['Shared','12345',10,['County 0','County 1']]}};
 const card='<article id="nc-shared"></article>';
 const read=f=>f.endsWith('.json')?JSON.stringify(data):/county-[01]\//.test(f)?card:'';
 assert.equal(checkCountyPages(read).memberships,2);
 for(const html of ['',card+card,card.replace('shared','wrong')])assert.throws(()=>checkCountyPages(f=>f==='docs/es/counties/county-1/index.html'?html:read(f)));
});
test('Wayne reports require bilingual fields and manual review',()=>{
 const d=JSON.parse(readFileSync('data/county-leads/wayne-public.json'));
 assert.ok(validateWayne(d).length>=7);
 d.records[0].manual_review=false;
 assert.throws(()=>validateWayne(d));
});
