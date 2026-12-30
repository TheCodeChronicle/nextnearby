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

import {gaps} from './seo-compare.mjs';
import {missingDays,daysBefore} from './seo-history.mjs';
const now=Date.parse('2026-12-27T20:00:00Z');
const saved=n=>Array.from({length:n},(_,i)=>({day:daysBefore(now,3+i),queries:[],pages:[]}));
test('backfill window holds 90 days',()=>{
 assert.equal(missingDays([],now,200).length,90);
 assert(compare(saved(90),{days:90}).available.includes(90));
});
test('7, 14 and 30 day comparisons need both periods',()=>{
 for(const n of [7,14,30]){
  assert.equal(compare(saved(n*2),{days:n}).comparable,true);
  assert.equal(compare(saved(n*2-1),{days:n}).comparable,false);
 }
});
test('gaps are grouped and explained',()=>{
 assert.deepEqual(gaps(saved(90),now),[]);
 const out=gaps(saved(30),now);
 assert.equal(out.length,1);assert.equal(out[0].days,60);assert.equal(out[0].reason,'not collected yet');
 assert.match(gaps([],now).at(-1).reason,/^recent/);
});

test('missing page details suppress only page comparisons',()=>{
 const sample=rows.map((r,i)=>({...r,pages:i===13?[]:[q('p',100,3)]}));
 const result=compare(sample,{days:7});
 assert.deepEqual(result.canCompare,{queries:true,pages:false});
 assert.equal(result.current.pageDays,6);
 assert.equal(result.pages[0].status,null);
 assert.equal(result.pages[0].previous,null);
 assert.equal(result.queries.find(x=>x.name==='a').status,'rising');
});
test('no impressions means no measured daily position',()=>{
 const result=compare([{day:day(1),queries:[q('a',0,0)]}],{from:day(1),to:day(1)});
 assert.equal(result.queries[0].current.best,null);
 assert.equal(result.queries[0].current.latest,null);
});
