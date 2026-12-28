"use strict";
(()=>{
 const link=document.getElementById("home-updates");
 const nav=document.querySelector('.bottom-nav a[href="saved/"], .bottom-nav a[href="saved/#followed-towns"]');
 if(!link||!nav)return;
 const badge=document.createElement("b");
 badge.className="update-badge";
 badge.hidden=true;
 nav.append(badge);
 let cache=null,request=null,expires=0,generation=0;
 function display(count){
  link.hidden=badge.hidden=!count;
  if(!count){
   nav.removeAttribute("aria-label");
   return;
  }
  const label=count===1?"1 project changed":count.toLocaleString()+" projects changed";
  document.getElementById("home-update-count").textContent=label;
  badge.textContent=count>99?"99+":String(count);
  nav.setAttribute("aria-label",(nav.hash?"My Towns":"Saved")+" · "+label);
 }
 function recordsForHome(){
   if(request)return request;
   if(cache&&Date.now()<expires)return Promise.resolve(cache);
   request=fetch("search/tracking.json",{cache:"no-cache"}).then(async response=>{
    if(!response.ok)throw Error();
    const rows=await response.json();
    if(!Array.isArray(rows)||!rows.length||rows.some(r=>!r.id))throw Error();
    cache=new Map(rows.map(r=>[r.id,r]));
    expires=Date.now()+300000;
    return cache;
   }).finally(()=>{request=null;});
   return request;
 }
 async function refresh(){
  const turn=++generation;
  try{
   const ids=NextNearbyFavorites.read();
   const seen=JSON.parse(localStorage.getItem("nextnearby-reviewed-v1")||"{}");
   const alerts=JSON.parse(localStorage.getItem("nextnearby-searches-v1")||"[]");
   const tracking=localStorage.getItem("nextnearby-snapshot-v1")&&NextNearbyTowns.read().length;
   if(!ids.some(id=>seen[id])&&!alerts.length&&!tracking){display(0);window.dispatchEvent(new CustomEvent("nextnearby-tracking-ready"));return;}
   const records=await recordsForHome();
   if(turn!==generation)return;
   const saved=NextNearbyUpdates.saved(records,ids,seen);
   display(NextNearbyUpdates.collect(records,saved).length);
   window.dispatchEvent(new CustomEvent("nextnearby-tracking-ready"));
  }catch{
   if(turn===generation){cache=null;display(0);}
  }
 }
 window.addEventListener("storage",event=>{
  if(!event.key||event.key.startsWith("nextnearby-"))refresh();
 });
 window.addEventListener("pageshow",e=>{if(e.persisted)refresh();});
 document.addEventListener("visibilitychange",()=>{if(!document.hidden)refresh();});
 const pending=new Map();
 let latest=0;
 window.addEventListener("nextnearby-town",async event=>{
  const {town,active}=event.detail;
  const ticket=++latest;
  pending.delete(town.slug);
  if(!active){refresh();return;}
  pending.set(town.slug,ticket);
  const feedback=document.getElementById("follow-feedback");
  function tell(message){
   if(feedback&&ticket===latest)feedback.textContent=town.name+" · "+message;
  }
  tell("Following. Setting up project updates…");
  try{
   const records=await recordsForHome();
   if(pending.get(town.slug)!==ticket||!NextNearbyTowns.read().some(t=>t.slug===town.slug))return;
   const key="nextnearby-snapshot-v1";
   const data=JSON.parse(localStorage.getItem(key)||'{"towns":[],"stages":{}}');
   if(!Array.isArray(data.towns)||!data.stages||typeof data.stages!=="object"||Array.isArray(data.stages))throw Error();
   if(!data.towns.includes(town.slug)){
    for(const row of records.values()){
     if(row.slug===town.slug)data.stages[row.id]=row.stage==="propsoed"?"proposed":row.stage;
    }
    data.towns.push(town.slug);
    localStorage.setItem(key,JSON.stringify(data));
   }
   tell("Following. Check My updates for new projects and stage changes.");
   refresh();
  }catch{
   cache=null;
   tell("Following saved. Start tracking from Search → My town updates when storage and data are available.");
  }finally{
   if(pending.get(town.slug)===ticket)pending.delete(town.slug);
  }
 });
 // Let the initial page load finish before downloading optional update data.
 function initialRefresh(){
  if(document.hidden)return;
  if(typeof window.requestIdleCallback==="function"){
   window.requestIdleCallback(()=>{if(!document.hidden)refresh();},{timeout:2000});
  }else{
   window.setTimeout(()=>{if(!document.hidden)refresh();},250);
  }
 }
 if(document.readyState==="complete")initialRefresh();
 else window.addEventListener("load",initialRefresh,{once:true});
})();
