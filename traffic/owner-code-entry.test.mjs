import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const html=readFileSync(new URL('./dashboard.html',import.meta.url),'utf8');
const start=html.indexOf('function submitCompleteCode()');
const end=html.indexOf("bindAuth('resetPassword'",start);
assert.ok(start>=0&&end>start);
function harness(clip=''){
 const button={disabled:false},submits=[];
 const field={value:'',focus(){}};
 const copied=[];
 const els={copySetupKey:{},manualSetup:{textContent:""},enroll:{hidden:true},setupCopyStatus:{},ownerCode:field,authMessage:{textContent:''},pasteAuthenticator:{},challenge:{hidden:false,querySelector:()=>button,requestSubmit(){submits.push(field.value);button.disabled=true}}};
 vm.runInNewContext(html.slice(start,end),{attempt:'a',el:id=>els[id],navigator:{clipboard:{readText:async()=>clip,writeText:async text=>copied.push(text)}}});
 return {copied,submits,els,field,type(v){field.value=v;field.oninput()}};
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

test('copy setup key only during a visible enrollment challenge',async()=>{
 const {els,copied}=harness();
 els.manualSetup.textContent='fixture';
 await els.copySetupKey.onclick();
 els.enroll.hidden=false;els.challenge.hidden=true;
 await els.copySetupKey.onclick();
 assert.deepEqual(copied,[]);
 els.challenge.hidden=false;
 await els.copySetupKey.onclick();
 assert.deepEqual(copied,['fixture']);
 assert.doesNotMatch(els.setupCopyStatus.textContent,/fixture/);
});
