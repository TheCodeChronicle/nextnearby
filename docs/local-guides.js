(()=>{
 const input=document.getElementById('guide-find'),sort=document.getElementById('guide-sort');
 const alpha=document.getElementById('guide-alpha'),results=document.getElementById('guide-results');
 const tidy=s=>s.toLowerCase().replace(/[^a-z0-9]/g,'');
 const cards=Array.from(alpha.querySelectorAll('[data-guide]'));
 const render=()=>{
  const term=tidy(input.value),order=sort.value;
  const filtered=cards.filter(c=>tidy(c.dataset.guide).includes(term));
  if(order!=='name')filtered.sort((a,b)=>Number(b.dataset[order])-Number(a.dataset[order]));
  const simple=!term&&order==='name';
  results.replaceChildren();
  results.hidden=simple;alpha.hidden=!simple;
  if(!simple)for(const card of filtered)results.append(card.cloneNode(true));
  document.getElementById('guide-count').textContent=filtered.length?filtered.length+' of '+cards.length+' town guides':'No matching guide. Try a shorter name or browse all counties.';
 };
 input.addEventListener('input',render);sort.addEventListener('change',render);
 document.querySelector('.nn-tools').hidden=false;render();
})();