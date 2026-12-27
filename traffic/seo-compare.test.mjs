import {test} from 'node:test';
import assert from 'node:assert/strict';
import {compare,status,advice} from './seo-compare.mjs';
const day=n=>new Date(Date.UTC(2026,11,n)).toISOString().slice(0,10);
const q=(name,impressions,position,clicks=0)=>({name,clicks,impressions,position});
const rows=Array.from({length:14},(_,i)=>({day:day(i+1),collected_at:'2026-12-20T00:00:00Z',pages:[],queries:i<7?[q('a',10,8),q('gone',5,3)]:[q('a',20,4,2),q('fresh',5,6)]}));
test('equal periods, weighted position, CTR and new or missing items',()=>{
 const out=compare(rows,{days:7});
 assert.equal(out.comparable,true);assert.equal(out.previous.to,day(7));assert.equal(out.current.from,day(8));
 const by=Object.fromEntries(out.queries.map(x=>[x.name,x]));
 assert.equal(by.a.status,'rising');assert.equal(by.a.current.ctr,10);assert.equal(by.a.current.position,4);
 assert.equal(by.fresh.status,'new');assert.equal(by.gone.status,'missing');assert.equal(by.gone.current,null);
 const w=compare([{day:day(1),queries:[q('a',10,2)]},{day:day(2),queries:[q('a',30,6)]}],{from:day(1),to:day(2)});
 assert.equal(w.queries[0].current.position,5);
});
test('gaps disable comparison instead of counting zero',()=>{
 const gap=rows.filter(r=>r.day!==day(3));
 const out=compare(gap,{days:7});assert.equal(out.comparable,false);assert.equal(out.queries[0].status,null);
 assert.deepEqual(compare(rows.filter(r=>r.day!==day(12)),{}).available,[]);
});
test('empty history and invalid input',()=>{
 assert.equal(compare([],{days:7}).stored,0);
 assert.equal(compare(rows,{from:'2026-02-30',to:day(3)}).current,null);
 assert.equal(compare(rows,{days:30}).current,null);
});
test('small samples and conflicting signals',()=>{
 assert.equal(status({impressions:3,position:1},{impressions:1,position:9}),'steady');
 assert.equal(status({impressions:50,position:9},{impressions:20,position:4}),'mixed');
 assert.match(advice('pages',{impressions:100,position:14,ctr:0},'steady'),/first page/);
});
