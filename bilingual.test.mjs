import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,readdirSync} from 'node:fs';
import {ui,stages} from './bilingual.mjs';
const read=file=>readFileSync('docs/'+file,'utf8');

test('Spanish catalog covers current project stages and required controls',()=>{
 for(const row of JSON.parse(read('search/projects.json')))assert.ok(Object.hasOwn(stages,row.stage),row.stage);
 for(const key of ['Search','Home','More','Map','Saved','Clear filters','Privacy Policy'])assert.ok(ui[key],key);
 for(const [key,value] of Object.entries({...ui,...stages})){
  assert.ok(value.trim()&&!/[<>�]|undefined|TODO/.test(value),key);
  assert.deepEqual(value.match(/\d+/g),key.match(/\d+/g),key);
 }
});
test('generated language assets load on shared and legacy pages',()=>{
 for(const path of ['','advertise/','privacy/','search/','faq/','contact/']){
  assert.equal(read(path+'index.html').split('/nn-language.js').length,2,path);
 }
 assert.ok(!read('nn-language.js').includes('/*catalog*/'));
});
test('project indexes have reciprocal alternates and identical record IDs',()=>{
 const sitemap=read('sitemap.xml');
 const files=readdirSync('docs/project-index');
 assert.ok(files.length);
 for(const slug of files){
  const path='project-index/'+slug+'/';
  const en=read(path+'index.html'),es=read('es/'+path+'index.html');
  const ids=html=>[...new Set([...html.matchAll(/href="\/project\/([a-f0-9]{32})\//g)].map(m=>m[1]))].sort();
  assert.ok(ids(es).length,slug);
  assert.deepEqual(ids(es),ids(en),slug);
  for(const [lang,html] of [['en',en],['es',es]]){
   const url=html.match(/rel="canonical" href="([^"]+)"/)[1];
   assert.ok(sitemap.includes('<loc>'+url+'</loc>'));
   assert.ok(html.includes('<html lang="'+lang+'">'));
   for(const version of [en,es])assert.ok(version.includes('hreflang="'+lang+'" href="'+url+'"'));
  }
 }
});
