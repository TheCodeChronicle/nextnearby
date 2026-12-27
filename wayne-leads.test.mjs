import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {validateWayne} from './wayne-leads.mjs';
const data=JSON.parse(readFileSync('data/county-leads/wayne-public.json','utf8'));
test('Wayne research boundaries and translations',()=>{
 assert.ok(validateWayne(data).length>=4);
 for(const mutate of [d=>d.confirmed_openings=true,d=>d.records[0].manual_review=false,d=>d.records[0].sources=['javascript:alert(1)'],d=>d.records[0].description=['English'],d=>d.records.push(d.records[0])]){
  const copy=structuredClone(data);mutate(copy);assert.throws(()=>validateWayne(copy));
 }
});
test('generated bilingual pages remain accessible but excluded from sitemap',()=>{
 for(const prefix of ['','/es']){
  const html=readFileSync('docs'+prefix+'/county-leads/wayne/index.html','utf8');
  assert.match(html,/name="robots" content="noindex,follow"/);
  assert.ok(html.includes('<a href="/" data-wayne-home>'+(prefix?'Inicio':'Home')+'</a>'));
  for(const r of data.records){
   const name=r.name.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
   assert.ok(html.includes('<h2 translate="no">'+name+'</h2>'));
  }
  assert.equal((html.match(/<article data-wayne-lead/g)||[]).length,data.records.length);
  assert.ok(html.includes('data-wayne-language="en"')&&html.includes('data-wayne-language="es"'));
  assert.match(html,/wayne-leads\.js/);
  const county=readFileSync('docs'+prefix+'/counties/wayne/index.html','utf8');
  assert.ok(county.includes('href="'+prefix+'/county-leads/wayne/"'));
 }
 assert.ok(!readFileSync('docs/sitemap.xml','utf8').includes('/county-leads/wayne/'));
});

test('category survives language links without sharing free-text search',async()=>{
 const {runInNewContext}=await import('node:vm');
 const field=value=>({value,addEventListener(){}});
 const fields={'wayne-count':{},'wayne-controls':{},'wayne-query':field('private text'),'wayne-category':{...field(''),options:[]}};
 const link={...field(''),dataset:{wayneLanguage:'en'},getAttribute(){return this.href},setAttribute(k,v){this[k]=v}};
 const home={};
 const document={documentElement:{lang:'es'},getElementById:id=>fields[id],
   querySelector:q=>q==='[data-wayne-home]'?home:null,
   querySelectorAll:q=>q==='[data-wayne-language]'?[link]:[]};
 runInNewContext(readFileSync('docs/wayne-leads.js','utf8'),{document,window:{addEventListener(){}},location:{hash:'#category=residential'},URLSearchParams});
 assert.equal(fields['wayne-category'].value,'residential');
 assert.equal(link.href,'/county-leads/wayne/#category=residential');
 assert.equal(home.textContent,'Inicio');
});
