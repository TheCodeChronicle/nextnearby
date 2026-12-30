import {test} from 'node:test';
import assert from 'node:assert/strict';
import {insights,lostPages} from './seo-insights.mjs';
const day=n=>new Date(Date.UTC(2026,11,n)).toISOString().slice(0,10);
const now=Date.parse('2026-12-16T12:00:00Z');
const history=Array.from({length:14},(_,i)=>({day:day(i+1),queries:[],pages:[{name:'p',clicks:i<7?5:1,impressions:i<7?100:40,position:5}]}));
const snapshot={checked:'2026-12-16T11:00:00Z',urls:[],inventory:[{verdict:'PASS'}],inventoryTotal:10};
test('quiet when healthy, flags comparable declines',()=>{
 const ids=insights({snapshot,history:history.map(r=>({...r,pages:history[0].pages})),scheduled:true,now}).alerts;
 assert.deepEqual(ids,[]);
 const out=insights({snapshot,history,scheduled:true,now},{days:7});
 assert.deepEqual(out.alerts.map(a=>a.id).sort(),['clicks','ctr','impressions']);
 assert.equal(out.report.current.impressions,280);assert.match(out.text,/weekly/);
});
test('missing data raises failures, not traffic declines',()=>{
 const ids=insights({snapshot:null,history:null,renew:true,now}).alerts.map(a=>a.id);
 assert.deepEqual(ids.sort(),['auth','history','schedule','snapshot']);
 assert.equal(insights({snapshot,history:history.slice(8),scheduled:true,now}).alerts.length,0);
});
test('lost verdicts persist until the page passes again',()=>{
 const prior={inventory:[{path:'/a/',verdict:'PASS'}]};
 const lost=lostPages(prior,[{path:'/a/',status:200,verdict:'NEUTRAL'}],'t1');
 assert.equal(lost[0].path,'/a/');
 assert.equal(lostPages({lost},[{path:'/a/',status:429}],'t2').length,1);
 assert.equal(lostPages({lost},[{path:'/a/',status:200,verdict:'PASS'}],'t3').length,0);
});

test('metadata alerts cover both languages',()=>{
 const audit={issues:[{route:'/a/',issue:'Missing title'}],bilingual:{english:10,untranslatedEnglish:4,issues:[],metadata:[{route:'/es/a/',issue:'Spanish description missing'}]}};
 const ids=insights({snapshot:null,history:[],audit}).alerts.map(a=>a.id);
 for(const id of ['metadata','spanish','untranslated'])assert(ids.includes(id));
 assert(!ids.includes('language'));
 assert(insights({snapshot:null,history:[],audit:null}).alerts.some(a=>a.id==='audit'));
});

test('empty daily details never become zero totals or decline alerts',()=>{
 for(const n of [1,7,30]){
  const samples=Array.from({length:n*2},(_,i)=>({...history[0],day:day(15+i-2*n),pages:i===2*n-1?[]:history[0].pages}));
  const out=insights({snapshot,history:samples,scheduled:true,now},{days:n});
  assert.equal(out.report.current,null);
  assert.equal(out.report.previous,null);
  assert.deepEqual(out.alerts.map(x=>x.id),['pageCoverage']);
  assert.match(out.text,/Unavailable/);
 }
});
test('reported zero clicks remain valid when Google supplies page impressions',()=>{
 const out=insights({snapshot,history:[{day:day(14),pages:[{name:'p',clicks:0,impressions:2,position:3}]}],scheduled:true,now},{days:1});
 assert.equal(out.report.current.clicks,0);
 assert.equal(out.report.current.impressions,2);
});
