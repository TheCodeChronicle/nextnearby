"use strict";
(()=>{
 const query=document.getElementById('wayne-query'),category=document.getElementById('wayne-category');
 if(!query||!category)return;
 const cards=[...document.querySelectorAll('[data-wayne-lead]')];
 const fold=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
 const labels={industrial:['Industrial','Industria'],commercial:['Commercial','Comercio'],residential:['Residential','Vivienda'],business:['Business','Negocios']};
 function render(){
  const es=document.documentElement.lang==='es',terms=fold(query.value).split(/\s+/).filter(Boolean);
  const home=document.querySelector('[data-wayne-home]');
  if(home)home.textContent=es?'Inicio':'Home';
  document.querySelector('[data-wayne-nav]')?.setAttribute('aria-label',es?'Idioma':'Language');
  for(const a of document.querySelectorAll('[data-wayne-language]')){
   const path=a.dataset.wayneLanguage==='es'?'/es/county-leads/wayne/':'/county-leads/wayne/';
   const href=category.value?path+'#category='+encodeURIComponent(category.value):path;
   if(a.getAttribute('href')!==href)a.setAttribute('href',href);
  }
  let count=0;
  for(const card of cards){card.hidden=Boolean(category.value&&card.dataset.category!==category.value)||terms.some(t=>!fold(card.textContent).includes(t));if(!card.hidden)count++;}
  for(const option of category.options)option.textContent=option.value?labels[option.value][es?1:0]:(es?'Todas':'All');
  document.getElementById('wayne-count').textContent=es?count+' de '+cards.length+' informes · verificación pendiente':count+' of '+cards.length+' reports · verification pending';
 }
 const selected=new URLSearchParams(location.hash.slice(1)).get('category');
 if(Object.hasOwn(labels,selected))category.value=selected;
 document.getElementById('wayne-controls').hidden=false;
 for(const link of document.querySelectorAll('[data-wayne-language]'))link.addEventListener('click',()=>{try{localStorage.setItem('nextnearby-language',link.dataset.wayneLanguage)}catch{}});
 query.addEventListener('input',render);category.addEventListener('change',()=>{
  render();
  if(!location.hash||location.hash.startsWith('#category=')){
   try{history.replaceState(history.state,'',location.pathname+location.search+(category.value?'#category='+encodeURIComponent(category.value):''))}catch{}
  }
 });window.addEventListener('nn-language-change',render);render();
})();
