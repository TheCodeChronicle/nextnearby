import {test} from 'node:test';
import assert from 'node:assert/strict';
import {businessSearchDescription,businessLocationContext} from './business-search-content.mjs';
test('source-backed metadata distinguishes locations without asserting opening',()=>{
 const a={label:'Example Coffee',place:'Clayton',state:'Proposal submitted',evidence:{location:'100 Main Street'}};
 const b={...a,evidence:{location:'200 Main Street'}};
 assert.notEqual(businessSearchDescription(a),businessSearchDescription(b));
 assert.match(businessSearchDescription(a),/Reported location: 100 Main Street/);
 assert.match(businessSearchDescription(a),/Proposal submitted/);
 assert(!businessSearchDescription(a).includes('Verified open'));
});
test('missing evidence remains absent and context is escaped',()=>{
 assert.equal(businessLocationContext(null,String),'');
 assert.equal(businessSearchDescription({label:'Example',place:'Dunn',state:'Announced'}),'Example in Dunn, NC: Announced.');
 const escape=s=>s.replaceAll('<','&lt;').replaceAll('>','&gt;');
 assert.match(businessLocationContext({location:'<test>',center:'Sample center'},escape),/&lt;test&gt;/);
 assert(businessSearchDescription({label:'x'.repeat(100),place:'y'.repeat(70),state:'z'.repeat(110)}).length<=200);
});
