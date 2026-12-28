import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const src=readFileSync(new URL('./server.mjs',import.meta.url),'utf8');
const body=src.slice(src.indexOf('async function reportRows('),src.indexOf('function localRows('));
function load(total){
 const row={hour:'2026-12-27T12:00:00Z',event:'view',page:'home',via:'entry',screen:'small',item:'',country:'US',total:1};
 let sent=0;
 const fetch=async()=>{const n=Math.min(500,total-sent);sent+=n;return {ok:true,json:async()=>Array(n).fill(row)}};
 return new Function('configured','process','dbBase','dbHeaders','fetch',body+';return reportRows')(()=>true,{env:{}},()=>'http://x/',()=>({}),fetch);
}
test('small report is complete',async()=>{const r=await load(1200)();assert.equal(r.length,1200);assert.notEqual(r.truncated,true)});
test('large report keeps newest rows and is marked',async()=>{const r=await load(25000)();assert.equal(r.length,20000);assert.equal(r.truncated,true)});
