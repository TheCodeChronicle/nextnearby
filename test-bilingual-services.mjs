import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,mkdirSync,mkdtempSync,writeFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import vm from 'node:vm';
import {canonicals,metaTags} from './seo-head.mjs';
import {publishSpanish} from './spanish-pages.mjs';
import {ui} from './bilingual.mjs';
test('service pages have reciprocal links and use original scripts',()=>{
 const cwd=process.cwd(),tmp=mkdtempSync(join(tmpdir(),'nn-services-'));
 try{
  process.chdir(tmp);
  const base='https://nextnearby.onrender.com',urls=new Set();
  for(const path of ['advertise','privacy','local','counties']){
   mkdirSync('docs/'+path,{recursive:true});
   let src=['local','counties'].includes(path)?'<html lang="en"><head></head><main><h1>Counties</h1></main></html>':readFileSync(join(cwd,'docs',path,'index.html'),'utf8');
   if(!src.includes('</head>'))src=src.replace('</style>','</style></head><body>');
   writeFileSync('docs/'+path+'/index.html',src.replace('</head>','<script defer src="/nn-language.js"></script></head>'));
  }
  publishSpanish({base,urls,esc:s=>s.replaceAll('&','&amp;').replaceAll('"','&quot;'),records:[],projects:[]});
  for(const [slug,asset] of [['privacy','preferences.js'],['advertise','partners.js']]){
   const path='/'+slug+'/',es=readFileSync('docs/es'+path+'index.html','utf8');
   assert.ok(urls.has(base+path)&&urls.has(base+'/es'+path));
   for(const prefix of ['','/es']){
    const doc=readFileSync('docs'+prefix+path+'index.html','utf8');
    assert.deepEqual(canonicals(doc).map(a=>a.href),[base+prefix+path]);
    assert.equal(metaTags(doc,'name','description').length,1);
   }
   assert.ok(es.includes('src="'+path+asset+'"'));
   assert.ok(es.includes('hreflang="en" href="'+base+path+'"'));
   assert.ok(es.includes('rel="canonical" href="'+base+'/es'+path+'"'));
   assert.ok(es.includes('<h1>'+ui[slug==='privacy'?'Privacy and your choices':'Meet the people following your town.']+'</h1>'));
  }
 }finally{process.chdir(cwd);rmSync(tmp,{recursive:true,force:true})}
});
test('localized campaign report preserves names and clears stale counts',async()=>{
 const nodes={},events={};
 const get=id=>nodes[id]??={add(){},setAttribute(){},querySelector:()=>({})};
 const window={nnTranslate:v=>ui[v]??v,addEventListener:(k,f)=>events[k]=f};
 vm.runInNewContext(readFileSync('docs/advertise/partners.js','utf8').replace('/*CONFIG*/null','{"towns":{},"founders":[],"placements":[]}'),{document:{getElementById:get,addEventListener(){}},window,location:{hash:''},Option:class{constructor(text,value){this.text=text;this.value=value}}});
 const open=value=>get('file').onchange({target:{files:[{size:100,text:async()=>JSON.stringify(value)}]}});
 await open({format:'nextnearby-partner-1',name:'Home',period:'Test',displays:10,clicks:1});
 assert.match(get('stats').textContent,/^Home · Test · 10 visualizaciones · 1 clic/);
 await open({});
 assert.equal(get('stats').textContent,ui['Choose a NextNearby campaign report.']);
});
test('opt-out is stored with a translated status and privacy signals take priority',()=>{
 const nodes={on:{},off:{},result:{}},values=new Map(),navigator={globalPrivacyControl:false},events={};
 vm.runInNewContext(readFileSync('docs/privacy/preferences.js','utf8'),{
  document:{getElementById:id=>nodes[id]},window:{addEventListener:(k,f)=>events[k]=f},navigator,
  localStorage:{getItem:k=>values.get(k)??null,setItem:(k,v)=>values.set(k,v),removeItem:k=>values.delete(k)}
 });
 assert.equal(nodes.result.textContent,'All analytics are off.');
 assert.equal(values.size,0);
 navigator.globalPrivacyControl=true;
 events.pageshow();
 assert.equal(nodes.on.disabled,true);
 nodes.on.onclick();
 assert.equal(values.size,0);
 navigator.globalPrivacyControl=false;
 nodes.off.onclick();
 assert.equal(values.get('nn-analytics-v1'),'0');
 assert.ok(ui[nodes.result.textContent]);
});
