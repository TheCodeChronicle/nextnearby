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
})();
