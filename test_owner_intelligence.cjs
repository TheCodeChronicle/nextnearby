const assert=require('node:assert/strict'),vm=require('node:vm');
const els={};class E{constructor(t,v=''){this.value=v;this.style={};this.items=[]}append(n){this.items.push(n)}add(n){this.append(n)}replaceChildren(...items){this.items=items}focus(){}setAttribute(){}}
const getElementById=k=>els[k]??=new E();
getElementById('rank').value='view';
const ctx={document:{getElementById,createElement:()=>new E()},Option:E};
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
