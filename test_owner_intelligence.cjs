const assert=require('node:assert/strict'),vm=require('node:vm');
const els={};class E{constructor(t,v=''){this.value=v;this.style={};this.items=[]}append(n){this.items.push(n)}add(n){this.append(n)}replaceChildren(...items){this.items=items}focus(){}reset(){}querySelector(){return new E()}get childElementCount(){return this.items.length}setAttribute(){}}
const getElementById=k=>els[k]??=new E();
getElementById('rank').value='view';
let cipher=null;
const ctx={window:{addEventListener(){}},crypto:require('node:crypto').webcrypto,TextEncoder,TextDecoder,structuredClone,URL,clearTimeout,setTimeout(){},localStorage:{getItem:()=>cipher,setItem:(k,v)=>cipher=v},document:{getElementById,createElement:()=>new E()},Option:E};
const code=require('fs').readFileSync('traffic/dashboard.html','utf8').split('<script>')[1].split('</script>')[0];
vm.runInNewContext(code,ctx);
const rows=[18,19].flatMap(d=>['view','outbound'].map(e=>['2026-12-'+d+'T12',e,'clayton','example.org',d,'small','listing','US']));
ctx.show(rows,'Test',{listing:'Example'});
els.from.value='2026-12-19';ctx.draw();
const output=()=>JSON.stringify(els.intel);
assert.match(output(),/Sat 07:00 ET/);assert.match(output(),/19 vs 18 · \+1/);assert.match(output(),/Example/);
assert.match(JSON.stringify(els.charts),/Clayton/);
ctx.show(rows.slice(2),'Partial');assert.match(output(),/Missing activity/);
els.geo.value='GB';ctx.draw();assert(els.intel.hidden);
console.log('PASS');

;(async()=>{
 const roster={towns:{clayton:'Clayton'},placements:[],founders:[]};
 ctx.roster=roster;
 const unlock=()=>vm.runInNewContext("token='a'.repeat(48);office(roster)",ctx);
 await unlock();
 assert.equal(els.office.hidden,false);
 const form=async name=>{
 for(const [id,v] of Object.entries({subject:name,area:'clayton',address:'https://example.com',rate:'79',memo:'test',coupon:''}))getElementById(id).value=v;
 await els.caseForm.onsubmit({preventDefault(){}});
 };
 await form('Example company');
 assert(cipher&&!cipher.includes('Example company'));
 const approve=()=>els.entries.items[0].items.at(-1).items[0].onclick();
 await approve();
 assert.match(JSON.stringify(els.totals),/79.00/);
 await form('Other company');await approve();
 assert.match(els.feedback.textContent,/overlapping/);
 const copy=cipher;
 const fresh={...ctx};vm.runInNewContext(code,fresh);
 await vm.runInNewContext("token='b'.repeat(48);office(roster)",fresh);
 assert.match(els.notice.textContent,/another report key/);assert.equal(copy,cipher);
 const next={...ctx};vm.runInNewContext(code,next);
 cipher=null;
 await vm.runInNewContext("token='a'.repeat(48);office(roster)",next);
 await els.restore.onchange({target:{files:[{size:copy.length,text:async()=>copy}]}});
 assert.match(JSON.stringify(els.entries),/Example company/);
 console.log('PASS encrypted storage, conflict check, wrong key preservation and restore');
})().catch(e=>{console.error(e);process.exitCode=1})
