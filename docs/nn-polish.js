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
