"use strict";
(()=>{
  const input=document.getElementById("query");
  if(!input)return;
  const cards=[...document.querySelectorAll("[data-search]")];
  const normalize=text=>text.toLowerCase().replace(/['’.]/g,"").replace(/[- ]+/g," ").trim();
  const filter=()=>{
    const query=normalize(input.value);
    let count=0;
    for(const card of cards){
      card.hidden=!normalize(card.dataset.search).includes(query);
      if(!card.hidden)count++;
    }
    document.getElementById("count").textContent=count+" matching locations";
  };
  input.addEventListener("input",filter);
  filter();
})();
