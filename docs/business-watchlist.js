"use strict";
const nnBusinessId=id=>typeof id==="string"&&/^[a-z0-9-]{1,150}$/.test(id);
function nnBusinessRead(raw){try{const a=JSON.parse(raw||"[]");return Array.isArray(a)?[...new Set(a.filter(nnBusinessId))].slice(0,1000):[]}catch{return []}}
function nnBusinessToggle(ids,id){if(!nnBusinessId(id))throw Error("Invalid business");if(ids.includes(id))return ids.filter(x=>x!==id);if(ids.length>=1000)throw Error("Watchlist full");return [...ids,id]}
if(typeof document!=="undefined")(()=>{
 const key="nextnearby-business-watchlist-v1",list=document.getElementById("business-watchlist-results"),status=document.getElementById("business-watchlist-status");
 let ids=[],rows;
 function refresh(){
  try{ids=nnBusinessRead(localStorage.getItem(key))}catch{ids=[]}
  if(list&&rows){
   list.replaceChildren();
   for(const id of ids){
    const r=rows.get(id);
    if(r)list.insertAdjacentHTML('beforeend',NNCards.card(r));
    else{
     const entry=document.createElement("article");
     entry.textContent="Saved business no longer in published registry.";
     const b=document.createElement("button");
     b.type="button";b.textContent="Remove";b.dataset.watchBusiness=id;
     entry.append(b);list.append(entry);
    }
   }
   if(!ids.length)list.textContent="No watched businesses yet.";
   status.textContent=ids.length+" watched businesses";
  }
  for(const b of document.querySelectorAll("[data-watch-business],[data-watch-project]")){
   const active=b.dataset.watchProject?window.NextNearbyFavorites?.has(b.dataset.watchProject):ids.includes(b.dataset.watchBusiness);
   b.setAttribute("aria-pressed",String(!!active));
   b.title=active?"Remove from saved":"Save";
  }
 }
 document.addEventListener("click",event=>{
  const b=event.target.closest("button[data-watch-business],button[data-watch-project]");
  if(!b)return;
  try{
   if(b.dataset.watchProject)NextNearbyFavorites.toggle(b.dataset.watchProject,b.projectRecord);
   else localStorage.setItem(key,JSON.stringify(nnBusinessToggle(nnBusinessRead(localStorage.getItem(key)),b.dataset.watchBusiness)));
   refresh();
  }catch{
   let message=document.getElementById("nn-save-error");
   if(!message){
    message=document.createElement("p");message.id="nn-save-error";message.setAttribute("role","alert");
   }
   b.parentElement.after(message);message.textContent="Could not update saved items. Check browser storage or remove a saved item.";
  }
 });
 window.addEventListener("storage",refresh);
 window.addEventListener("pageshow",refresh);
 document.addEventListener("nn-cards-ready",refresh);
 refresh();
 if(list)fetch("/business-cards.json",{cache:"no-cache"}).then(r=>{if(!r.ok)throw Error();return r.json()}).then(data=>{
  rows=new Map(data.filter(r=>nnBusinessId(r?.id)).map(r=>[r.id,r]));refresh();
 }).catch(()=>{status.textContent="Business records could not load. Your watchlist is still saved on this device.";});
})();
