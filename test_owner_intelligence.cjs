const assert=require('node:assert/strict'),vm=require('node:vm');
const els={};class E{constructor(t,v=''){this.value=v;this.style={};this.dataset={};this.classList={add(){},remove(){}};this.items=[]}append(n){this.items.push(n)}add(n){this.append(n)}replaceChildren(...items){this.items=items}focus(){}reset(){}querySelector(){return new E()}get childElementCount(){return this.items.length}setAttribute(){}}
const getElementById=k=>els[k]??=new E();
getElementById('rank').value='view';
let cipher=null;const preferences=new Map();
const ctx={window:{addEventListener(){}},location:{search:'',pathname:'/dashboard.html'},crypto:require('node:crypto').webcrypto,TextEncoder,TextDecoder,structuredClone,URL,clearTimeout,setTimeout(){},localStorage:{getItem:k=>k==='nn-office-v1'?cipher:preferences.get(k)??null,setItem:(k,v)=>{if(k==='nn-office-v1')cipher=v;else preferences.set(k,v)}},document:{getElementById,createElement:()=>new E(),querySelectorAll:()=>[],visibilityState:'visible',addEventListener(){}},Option:E};
const code=require('fs').readFileSync('traffic/dashboard.html','utf8').split('<script>')[1].split('</script>')[0];
vm.runInNewContext(code,ctx);
// Exercise the logout warning in an isolated browser context, without real credentials.
const warningEls={};
const warningContext={...ctx,location:{search:'?logout=unconfirmed',pathname:'/dashboard.html'},document:{...ctx.document,getElementById:k=>warningEls[k]??=new E()}};
vm.runInNewContext(code,warningContext);
assert.match(warningEls.authMessage.textContent,/Remote logout could not be confirmed/);
getElementById('searchMetric').value='impressions';
vm.runInNewContext("seoData.dates=[{name:'2026-12-01',clicks:0,impressions:3,position:2}];seoDraw()",ctx);
assert.match(JSON.stringify(els.googleTrend),/Peak 3/);
assert.match(JSON.stringify(els.googleTrend),/Dec 1/);
assert.equal(cipher,null,'session diagnostics must not overwrite encrypted office storage');
els.searchMetric.value='clicks';ctx.seoDraw();assert.match(JSON.stringify(els.googleTrend),/Peak 0/);
els.searchRange.value='7';els.searchRange.onchange();assert.equal(els.seoFrom.value,'2026-11-25');
els.seoFrom.value='2026-12-03';ctx.seoDraw();assert.match(JSON.stringify(els.googleTrend),/Choose an end/);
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
 for(const id of ['a','b']){
  const raw=require('node:crypto').createHash('sha256').update('NextNearby private office v1/'+id.repeat(48)).digest();
  ctx['testKey'+id]=await ctx.crypto.subtle.importKey('raw',raw,'AES-GCM',false,['encrypt','decrypt']);
 }
 const unlock=()=>vm.runInNewContext("token='session';officeKey=testKeya;office(roster)",ctx);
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
 const verify=raw=>els.verify.onchange({target:{files:[{size:raw.length,text:async()=>raw}]}});
 await verify(copy);assert.match(els.verifyResult.textContent,/Verified locally/);
 await verify(copy.slice(0,-4)+'0000');assert.match(els.verifyResult.textContent,/could not/);assert.equal(cipher,copy);
 const fresh={...ctx};vm.runInNewContext(code,fresh);
 await vm.runInNewContext("token='session';officeKey=testKeyb;office(roster)",fresh);
 assert.match(els.notice.textContent,/another report key/);assert.equal(copy,cipher);
 const next={...ctx};vm.runInNewContext(code,next);
 cipher=null;
 await vm.runInNewContext("token='session';officeKey=testKeyb;office(roster)",next);
 getElementById('priorKey').value='a'.repeat(48);
 await els.restore.onchange({target:{files:[{size:copy.length,text:async()=>copy}]}});
 assert.match(JSON.stringify(els.entries),/Example company/);
 assert.equal(els.priorKey.value,'');
 await verify(cipher);assert.match(els.verifyResult.textContent,/Verified locally/);
 let cloud={revision:null};
 const storage=new Map([['nn-office-v1',cipher]]);
 ctx.localStorage={getItem:k=>storage.get(k)??null,setItem:(k,v)=>storage.set(k,v)};
 ctx.fetch=async(url,{body})=>{
 const x=JSON.parse(body);
 if(x.op==='save'){assert.equal(x.base,cloud.revision);cloud={revision:'first',payload:x.payload}}
 return {ok:true,json:()=>cloud}
 };
 const client=async()=>{
 const context={...ctx};vm.runInNewContext(code,context);
 await vm.runInNewContext("token='session';officeKey=testKeyb;office(roster,true)",context);
 return els.syncNow.onclick;
 };
 const sync1=await client();await sync1();assert.equal(cloud.payload,cipher);
 storage.clear();
 const sync2=await client();await sync2();assert.equal(storage.get('nn-office-v1'),cipher);
 await form('Independent edit');
 cloud={revision:'second',payload:copy};
 const local=storage.get('nn-office-v1');
 await sync2();assert.match(els.syncState.textContent,/Versions differ/);
 assert.equal(storage.get('nn-office-v1'),local);assert.equal(cloud.payload,copy);
 console.log('PASS manual sync, empty device recovery and conflict preservation');
 console.log('PASS encrypted storage, conflict check, wrong key preservation and restore');
})().catch(e=>{console.error(e);process.exitCode=1})

