"use strict";
(()=>{
 const byId=id=>document.getElementById(id);
 const query=byId('lead-query'),saved=byId('saved-leads');
 const filters=['group','place','stage'].map(byId);
 const cards=[...document.querySelectorAll('[data-lead]')];
 const ids=new Set(cards.map(c=>c.dataset.lead));
 const key='nextnearby-wilson-leads-v1';
 const fold=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
 const text=(en,es)=>document.documentElement.lang==='es'?es:en;
 const index=new Map(cards.map(c=>[c,fold(['Wilson County Condado de Wilson',...Array.from(c.querySelectorAll('h2,p,strong,li,[lang]'),n=>n.textContent)].join(' '))]));
 const options=[...document.querySelectorAll('#wilson option')].map(o=>[o,o.textContent]);
 function read(){
  try{return new Set(JSON.parse(localStorage.getItem(key)||'[]').filter(id=>ids.has(id)))}
  catch{return new Set()}
 }
 function render(){
  const selected=read();
  const terms=fold(query.value).split(/\s+/).filter(Boolean);
  let count=0;
  for(const c of cards){
   const active=selected.has(c.dataset.lead);
   c.hidden=(saved.checked&&!active)||filters.some(f=>f.value&&c.dataset[f.id]!==f.value)||terms.some(t=>!index.get(c).includes(t));
   if(!c.hidden)count++;
   const button=c.querySelector('[data-save]');
   button.hidden=false;
   button.setAttribute('aria-pressed',String(active));
   button.textContent=active?text('Saved · Remove','Guardada · Quitar'):text('Save lead','Guardar referencia');
  }
  byId('lead-count').textContent=text(count+' of '+cards.length+' reports · verification pending',count+' de '+cards.length+' informes · verificación pendiente');
 }
 function localize(){
  for(const [option,en] of options)option.textContent=text(en,option.dataset.es);
  document.title=text('Wilson County research leads','Proyectos por verificar en el condado de Wilson')+' | NextNearby';
  render();
 }
 function reset(){
  for(const el of filters)el.value='';
  query.value='';
  saved.checked=false;
  render();
 }
 const params=new URLSearchParams(location.search);
 saved.checked=params.get('saved')==='1';
 const place=byId('place');
 if([...place.options].some(o=>o.value===params.get('place')))place.value=params.get('place');
 try{
  const term=sessionStorage.getItem('nn-wilson-query');
  sessionStorage.removeItem('nn-wilson-query');
  if(term&&!saved.checked&&!place.value&&!location.hash)query.value=term;
 }catch{}
 for(const c of cards){
  c.querySelector('[data-save]').onclick=()=>{
   const selected=read(),id=c.dataset.lead;
   if(!selected.delete(id))selected.add(id);
   const feedback=byId('lead-feedback');
   try{localStorage.setItem(key,JSON.stringify([...selected]));feedback.textContent='';render()}
   catch{feedback.textContent=text('Unable to save on this device.','No se pudo guardar en este dispositivo.')}
  };
  c.querySelector('a[href^="#"]')?.addEventListener('click',reset);
 }
 byId('lead-controls').hidden=false;
 query.oninput=render;
 for(const field of [...filters,saved])field.onchange=render;
 byId('reset-leads').onclick=reset;
 window.addEventListener('nn-language-change',localize);
 window.addEventListener('pageshow',localize);
 window.addEventListener('storage',render);
 localize();
})();
