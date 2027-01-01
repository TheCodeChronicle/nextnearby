import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const html=readFileSync(new URL('./dashboard.html',import.meta.url),'utf8');
const start=html.indexOf('function submitCompleteCode()');
const end=html.indexOf("bindAuth('resetPassword'",start);
assert.ok(start>=0&&end>start);
function harness(clip='', setupKey=''){
 const button={disabled:false},submits=[],copied=[];
 const field={value:'',focus(){}};
 const els={ownerCode:field,authMessage:{textContent:''},pasteAuthenticator:{},copySetupKey:{},manualSetup:{textContent:setupKey},enroll:{hidden:!setupKey},setupCopyStatus:{textContent:''},challenge:{hidden:false,querySelector:()=>button,requestSubmit(){submits.push(field.value);button.disabled=true}}};
 vm.runInNewContext(html.slice(start,end),{attempt:'a',el:id=>els[id],navigator:{clipboard:{readText:async()=>clip,writeText:async value=>{copied.push(value)}}}});
 return {submits,copied,els,field,type(v){field.value=v;field.oninput()}};
}
test('formatted exact codes submit once',()=>{
 for(const v of ['123456','123 456','123-456',' 123456\n']){
  const h=harness();h.type('12345');assert.equal(h.submits.length,0);
  h.type(v);h.type(v);assert.deepEqual(h.submits,['123456']);
 }
});
test('never truncate or extract a code from unrelated text',()=>{
 for(const v of ['1234567','code 123456','12a456']){const h=harness();h.type(v);assert.equal(h.submits.length,0);assert.equal(h.field.value,v)}
});
test('clipboard formatting and rejection',async()=>{
 const good=harness('123-456');await good.els.pasteAuthenticator.onclick();assert.deepEqual(good.submits,['123456']);
 const bad=harness('code 123456');await bad.els.pasteAuthenticator.onclick();assert.equal(bad.submits.length,0);
});

test('setup key copy requires active enrollment and visible challenge',async()=>{
 const h=harness('', 'TEST-ONLY-KEY');await h.els.copySetupKey.onclick();assert.deepEqual(h.copied,['TEST-ONLY-KEY']);
 assert.doesNotMatch(h.els.setupCopyStatus.textContent,/TEST-ONLY-KEY/);
 h.els.enroll.hidden=true;await h.els.copySetupKey.onclick();assert.equal(h.copied.length,1);
 h.els.enroll.hidden=false;h.els.challenge.hidden=true;await h.els.copySetupKey.onclick();assert.equal(h.copied.length,1);
 const empty=harness();await empty.els.copySetupKey.onclick();assert.equal(empty.copied.length,0);
});
