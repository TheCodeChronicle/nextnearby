'use strict';
(async()=>{
 const panel=document.querySelector('#nn-weekly');
 if(!panel)return;
 const key='nn-alert-preferences-v1',form=panel.querySelector('form'),status=panel.querySelector('[role=status]');
 const controls=[...form.querySelectorAll('input')];
 try{
  const saved=JSON.parse(localStorage.getItem(key)||'[]');
  for(const c of controls)c.checked=Array.isArray(saved)&&saved.includes(c.value);
 }catch{}
 form.onsubmit=e=>{
  e.preventDefault();
  try{
   localStorage.setItem(key,JSON.stringify(controls.filter(c=>c.checked).map(c=>c.value)));
   status.textContent='Saved on this device. Delivery is off and no payment was taken.';
  }catch{status.textContent='Your browser could not save these preferences.'}
 };
 let revision=0;
 async function refresh(){
 const current=++revision;
 for(const list of panel.querySelectorAll('ul'))list.replaceChildren();
 panel.querySelector('[data-pro-count]').textContent='';
 const towns=new Set(window.NextNearbyTowns?.read().map(t=>t.slug)||[]);
 const out=panel.querySelector('output');
 if(!towns.size){out.textContent='Follow a town to preview your week.';return}
 try{
  const response=await fetch('/updates/town-signals.json');
  if(!response.ok)throw Error();
  const {asOf,events}=await response.json();
  if(current!==revision)return;
  const rows=events.filter(e=>towns.has(e.slug));
  out.textContent=rows.length+' changes across your followed towns in the seven days ending '+asOf+'.';
  const matches=rows.filter(e=>e.topics.length&&e.change==='Record added');
  panel.querySelector('[data-pro-count]').textContent=matches.length+' newly tracked records with matching topics. Check original filing dates at the source.';
  for(const e of matches){
   const li=document.createElement('li'),a=document.createElement('a');
   a.href=e.route;a.textContent=e.topics.join(', ')+' · '+e.name+' · '+e.town;
   li.append(a);panel.querySelector('[data-pro-list]').append(li);
  }
  for(const e of rows){
   const li=document.createElement('li'),a=document.createElement('a');
   a.href=e.route;
   a.textContent=e.name+' · '+e.town;
   li.append(a,document.createTextNode(' — '+e.change+' ('+e.date+')'));
   panel.querySelector('ul').append(li);
  }
 }catch{if(current===revision)out.textContent='Weekly preview unavailable. Try again later.'}
 }
 window.addEventListener('nextnearby-town',refresh);
 window.addEventListener('storage',e=>{if(e.key==='nextnearby-followed-towns-v1')refresh()});
 await refresh();
})();
