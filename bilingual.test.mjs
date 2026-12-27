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
  const ids=html=>[...new Set([...html.matchAll(/href="\/(?:es\/)?project\/([a-f0-9]{32})\//g)].map(m=>m[1]))].sort();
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

test('every published Spanish route has a source, reciprocal alternates and canonical',()=>{
 const sitemap=read('sitemap.xml');
 const urls=new Set([...sitemap.matchAll(/<loc>([^<]+)<\/loc>/g)].map(m=>m[1]));
 const paths=[...urls].map(u=>new URL(u).pathname);
 for(const path of paths.filter(p=>p.startsWith('/counties/')))assert.ok(paths.includes('/es'+path),path);
 assert.ok(paths.includes('/es/counties/wilson/'));
 const links=h=>[...h.matchAll(/<a [^>]*href="(https:\/\/[^"]+)"/g)].map(m=>m[1]).filter(u=>!u.startsWith(new URL(sitemap.match(/<loc>([^<]+)/)[1]).origin+'/')).sort();
 for(const url of urls){
  const {pathname:path,origin}=new URL(url);
  if(!path.startsWith('/es/'))continue;
  const source=path.slice(3);
  assert.ok(urls.has(origin+source),path);
  const en=read(source.slice(1)+'index.html'),es=read(path.slice(1)+'index.html');
  for(const html of [en,es]){
   assert.ok(html.includes('hreflang="es" href="'+url+'"'),path);
   assert.ok(html.includes('hreflang="en" href="'+origin+source+'"'),path);
  }
  assert.ok(es.includes('lang="es"')&&es.includes('rel="canonical" href="'+url+'"'),path);
  assert.deepEqual(links(es),links(en),path);
  if(/^\/(businesses|project)\//.test(source)){
   const name=h=>h.match(/<h1[^>]*>(.*?)<\/h1>/)[1];
   assert.equal(name(es),name(en),path);
   const status=h=>h.match(/(?:<h2>(?:Latest recorded status|Recorded status)<\/h2><p>|<h2>(?:Último estado registrado|Estado registrado)<\/h2><p>|<p class="nn-project-stage">)<strong>([^<]+)<\/strong>/)?.[1];
   assert.ok(status(en),path);
   assert.equal(status(es),ui[status(en)]||stages[status(en)],path);
  }
 }
});
test('legal section order and Wilson directory are preserved',()=>{
 const terms=read('es/terms/index.html');
 for(const label of Object.keys(ui).filter(k=>/^\d+\. /.test(k)))assert.ok(terms.includes('>'+ui[label]+'<'),label);
 assert.ok(terms.includes('formulario de novedades locales'));
 const cards=h=>[...h.matchAll(/data-search="([^"]+)"/g)].map(m=>m[1]);
 assert.deepEqual(cards(read('counties/wilson/index.html')),cards(read('es/counties/wilson/index.html')));
 assert.match(read('es/counties/wilson/index.html'),/<h1>Condado de Wilson<\/h1>/);
});

test('location formatting never consumes project narrative ending in County',async()=>{
 const {formatSpanish}=await import('./locale-patterns.mjs');
 assert.equal(formatSpanish('Wilson County'),'Condado de Wilson');
 assert.equal(formatSpanish('The project is outside the jurisdiction of Lee County'),undefined);
 assert.equal(formatSpanish('Explore New Hanover County'),'Explora el condado de New Hanover');
});


test('plain-language search, status guide and navigation labels have Spanish translations',()=>{
 for(const key of ['Latest local updates','Local insights','What do project statuses mean?','Possible business type','How we know','Latest recorded status','Discover your community','Stay informed','Directories and resources','Real estate resources'])assert.ok(ui[key],key);
});
