"use strict";
(()=>{
 const query=document.getElementById('wayne-query'),category=document.getElementById('wayne-category');
 if(!query||!category)return;
 const cards=[...document.querySelectorAll('[data-wayne-lead]')];
 const fold=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
 const labels={industrial:['Industrial','Industria'],commercial:['Commercial','Comercio'],residential:['Residential','Vivienda'],business:['Business','Negocios']};
 function render(){
  const es=document.documentElement.lang==='es',terms=fold(query.value).split(/\s+/).filter(Boolean);
  let count=0;
  for(const card of cards){card.hidden=Boolean(category.value&&card.dataset.category!==category.value)||terms.some(t=>!fold(card.textContent).includes(t));if(!card.hidden)count++;}
  for(const option of category.options)option.textContent=option.value?labels[option.value][es?1:0]:(es?'Todas':'All');
  document.getElementById('wayne-count').textContent=es?count+' de '+cards.length+' informes · verificación pendiente':count+' of '+cards.length+' reports · verification pending';
 }
 document.getElementById('wayne-controls').hidden=false;
 for(const link of document.querySelectorAll('[data-wayne-language]'))link.addEventListener('click',()=>{try{localStorage.setItem('nextnearby-language',link.dataset.wayneLanguage)}catch{}});
 query.addEventListener('input',render);category.addEventListener('change',render);window.addEventListener('nn-language-change',render);render();
})();
