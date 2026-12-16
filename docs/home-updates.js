"use strict";
(()=>{
 const link=document.getElementById("home-updates");
 const nav=document.querySelector('.bottom-nav a[href="saved/"]');
 if(!link||!nav)return;
 const badge=document.createElement("b");
 badge.className="update-badge";
 badge.hidden=true;
 nav.append(badge);
 let cache=null,expires=0,generation=0;
 function display(count){
  link.hidden=badge.hidden=!count;
  if(!count){
   nav.removeAttribute("aria-label");
   return;
  }
  const label=count===1?"1 project changed":count.toLocaleString()+" projects changed";
  document.getElementById("home-update-count").textContent=label;
  badge.textContent=count>99?"99+":String(count);
  nav.setAttribute("aria-label","Saved · "+label);
 }
 async function refresh(){
  const turn=++generation;
  try{
   const ids=NextNearbyFavorites.read();
   const seen=JSON.parse(localStorage.getItem("nextnearby-reviewed-v1")||"{}");
   const alerts=JSON.parse(localStorage.getItem("nextnearby-searches-v1")||"[]");
   const tracking=localStorage.getItem("nextnearby-snapshot-v1")&&NextNearbyTowns.read().length;
   if(!ids.some(id=>seen[id])&&!alerts.length&&!tracking){display(0);return;}
   if(!cache||Date.now()>=expires){
    expires=Date.now()+300000;
    cache=fetch("search/projects.json",{cache:"no-cache"}).then(async response=>{
     if(!response.ok)throw Error();
     const rows=await response.json();
     if(!Array.isArray(rows)||!rows.length||rows.some(r=>!r.id))throw Error();
     return new Map(rows.map(r=>[r.id,r]));
    });
   }
   const records=await cache;
   if(turn!==generation)return;
   const saved=NextNearbyUpdates.saved(records,ids,seen);
   display(NextNearbyUpdates.collect(records,saved).length);
  }catch{
   if(turn===generation){cache=null;display(0);}
  }
 }
 window.addEventListener("storage",event=>{
  if(!event.key||event.key.startsWith("nextnearby-"))refresh();
 });
 window.addEventListener("pageshow",e=>{if(e.persisted)refresh();});
 document.addEventListener("visibilitychange",()=>{if(!document.hidden)refresh();});
 document.addEventListener("click",event=>{
  if(event.target.closest(".follow-town,.followed-card button"))refresh();
 });
 refresh();
})();
