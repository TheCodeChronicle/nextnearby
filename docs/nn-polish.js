(()=> {
 const search=document.getElementById('global-query');
 const areas=document.getElementById('areas');
 if(search&&areas){
   const form=search.closest('form');
   if(form&&!document.getElementById('nn-town-shortcut')){
     const link=document.createElement('a');
     link.id='nn-town-shortcut';link.href='#areas';link.textContent='Find my town';
     form.after(link);
   }
 }
 // Only collapse static listing grids; leave searchable/filterable results intact.
 for(const grid of document.querySelectorAll('.listing-grid')){
   if(grid.closest('form,[data-filterable]')||document.querySelector('input[type="search"],#global-query'))continue;
   const cards=[...grid.children];
   if(cards.length<11||cards.some(card=>card.hidden))continue;
   const extra=cards.slice(8);
   const button=document.createElement('button');
   button.type='button';button.className='nn-more';button.style.minHeight='44px';
   button.setAttribute('aria-expanded','false');
   const update=expanded=>{
     extra.forEach(card=>{card.hidden=!expanded;card.style.display=expanded?'':'none'});
     button.setAttribute('aria-expanded',String(expanded));
     button.textContent=expanded?'Show fewer listings':'Show all '+cards.length+' listings';
   };
   button.addEventListener('click',()=>update(button.getAttribute('aria-expanded')!=='true'));
   grid.after(button);update(false);
 }
})();

;(()=>{
 const section=document.getElementById('nn-local-highlights');
 const grid=section?.querySelector('.nn-town-grid');
 const input=document.getElementById('nn-town-query');
 const feedback=document.getElementById('nn-town-results');
 if(!grid||!input||!feedback)return;
 const cards=[...grid.querySelectorAll('.nn-town-card')];
 const more=document.createElement('button');more.type='button';more.className='nn-town-more';more.setAttribute('aria-expanded','false');grid.after(more);
 let expanded=false;
 const limit=3;
 more.addEventListener('click',()=>{expanded=!expanded;filter()});
 function order(){
   let selected=[];
   try{const raw=JSON.parse(localStorage.getItem('nextnearby-followed-towns-v1')||'[]');if(Array.isArray(raw))selected=raw.map(t=>t?.slug)}catch{}
   const followed=new Set(selected);
   [...cards].sort((a,b)=>Number(followed.has(b.dataset.townSlug))-Number(followed.has(a.dataset.townSlug))).forEach(card=>grid.append(card));
 }
 function filter(){
   const query=input.value.trim().toLowerCase();
   let count=0;
   for(const card of grid.querySelectorAll('.nn-town-card')){
     const name=card.querySelector('h3')?.textContent.toLowerCase()||'';
     const matches=!query||name.includes(query);
     card.hidden=!matches||(!query&&!expanded&&count>=limit);
     if(matches)count++;
   }
   more.hidden=Boolean(query)||count<=limit;
   more.setAttribute('aria-expanded',String(expanded));
   more.textContent=expanded?'Show fewer featured towns':'Show all '+count+' featured towns';
   feedback.textContent=count?(query||expanded||count<=limit?count+' featured town'+(count===1?'':'s'):'Showing '+limit+' of '+count+' featured towns'):'No featured towns match. Browse all towns below.';
 }
 input.closest('.nn-town-tools').hidden=false;
 input.addEventListener('input',filter);
 window.addEventListener('nextnearby-town',()=>{order();filter()});
 window.addEventListener('storage',e=>{if(!e.key||e.key==='nextnearby-followed-towns-v1'){order();filter()}});
 order();filter();
})();
