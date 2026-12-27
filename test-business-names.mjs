import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync,mkdirSync,writeFileSync,readFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {publishSpanish} from './spanish-pages.mjs';

test('Spanish headings preserve original business spelling and keep UI translated',()=>{
 const cwd=process.cwd(),folder=mkdtempSync(join(tmpdir(),'nn-names-'));
 try{
  process.chdir(folder);
  const base='https://nextnearby.onrender.com',urls=new Set();
  const esc=s=>s.replaceAll('&','&amp;').replaceAll('"','&quot;');
  const records=['Home','El Rincón','Retail & shopping','The "Home" Store','Café · Home'].map((label,i)=>({label,id:'store-'+i,state:'Coming soon',place:'Clayton'}));
  for(const r of [...records,{id:null,label:'Counties'}]){
   const dir='docs/'+(r.id?'businesses/'+r.id:'counties');
   mkdirSync(dir,{recursive:true});
   writeFileSync(dir+'/index.html','<html lang="en"><head></head><body><main><h1 class="name">'+esc(r.label)+'</h1><p>Opening calendar</p></main><script src="/nn-language.js"></script></body></html>');
  }
  mkdirSync('docs/local');writeFileSync('docs/local/index.html','<main></main>');
  publishSpanish({base,urls,esc,records,projects:[]});
  for(const r of records){
   const html=readFileSync('docs/es/businesses/'+r.id+'/index.html','utf8');
   assert.ok(html.includes('<h1 translate="no" class="name">'+esc(r.label)+'</h1>'));
   assert.ok(html.includes('<title>'+esc(r.label)+' en Clayton, NC'));
   assert.ok(!html.includes('<p>Opening calendar</p>'));
  }
 }finally{process.chdir(cwd);rmSync(folder,{recursive:true,force:true})}
});
