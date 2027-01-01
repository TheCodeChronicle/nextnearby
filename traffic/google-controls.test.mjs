import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';
const html=readFileSync(new URL('./dashboard.html',import.meta.url),'utf8');
const source=html.slice(html.indexOf('async function googleCall('),html.indexOf("el('googleConnect').onclick="));
for(const timeout of [false,true])test('Google report releases controls after '+(timeout?'timeout':'cancel'),async()=>{
 const controls={},calls=[];
 const el=id=>controls[id]??={dataset:{}};
 let expire;
 const ctx={el,token:'test',googleLoading:false,AbortController,overviewIssue(){},
  setTimeout(fn,ms){assert.equal(ms,90000);expire=fn},clearTimeout(){expire=null},
  async ownerFetch(path,{signal}){
   calls.push(path);
   if(path==='/google/status')return Response.json({configured:true,connected:true});
   return new Promise((_,reject)=>signal.addEventListener('abort',()=>reject(signal.reason)));
  }};
 runInNewContext(source,ctx);
 const pending=ctx.googleLoad();
 await new Promise(resolve=>setImmediate(resolve));
 assert.equal(el('googleStop').hidden,false);
 assert.equal(el('googleRefresh').disabled,true);
 if(timeout)expire();else el('googleStop').onclick();
 await pending;
 assert.equal(expire,null);
 assert.equal(el('googleStop').hidden,true);
 assert.equal(el('googleRefresh').disabled,false);
 assert.equal(el('googleCheck').disabled,false);
 assert.equal(el('googleStatus').dataset.connected,'true');
 assert.match(el('googleReportStatus').textContent,/Saved access is unchanged/);
 await ctx.googleLoad(false);
 assert.deepEqual(calls,['/google/status','/google/report','/google/status']);
});
