"use strict";
(()=>{
 const town=document.querySelector('#radar-town'),type=document.querySelector('#radar-type');
 const rows=[...document.querySelectorAll('article[data-place][data-group]')];
 function draw(){
  let n=0;
  for(const card of rows){
   card.hidden=!!((town.value&&town.value!==card.dataset.place)||(type.value&&type.value!==card.dataset.group));
   if(!card.hidden)n++;
  }
  document.querySelector('#radar-count').textContent=n?n+' matching record'+(n===1?'':'s'):'No matching observations. Source coverage may be incomplete.';
 }
 town.addEventListener('change',draw);
 type.addEventListener('change',draw);
 window.addEventListener('pageshow',draw);
 draw();
})();
