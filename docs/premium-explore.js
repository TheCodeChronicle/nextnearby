"use strict";
(()=>{
  const input=document.getElementById("query");
  if(!input)return;
  const cards=[...document.querySelectorAll("[data-search]")];
  const normalize=text=>text.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/^condado de +/,'').replace(/['’.]/g,"").replace(/[- ]+/g," ").trim();
  const coverage=document.getElementById("county-coverage");
  if(coverage)coverage.closest(".nn-county-filter").hidden=false;
  const filter=()=>{
    const query=normalize(input.value);
    let count=0;
    for(const card of cards){
      card.hidden=!normalize(card.dataset.search).includes(query)||(coverage&&coverage.value==="active"&&card.dataset.coverage!=="active");
      if(!card.hidden)count++;
    }
    document.getElementById("count").textContent=document.documentElement.lang.startsWith("es")?"Localidades encontradas: "+count:count+" matching locations";
  };
  input.addEventListener("input",filter);
  coverage?.addEventListener("change",filter);
  filter();
})();
