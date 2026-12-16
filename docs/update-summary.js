"use strict";
window.NextNearbyUpdates=(()=>{
 function saved(byId,ids,seen,next={}){
  const items=ids.map(id=>{
   const r=byId.get(id),old=seen[id],changes=[];
   const current={name:r?.name||old?.name||"Previously saved development",town:r?.town||old?.town||"",
    stage:r?.stage==="propsoed"?"proposed":r?.stage||"",missing:!r,
    source:typeof r?.opening_source==="string"&&r.opening_source.startsWith("https://")?r.opening_source:""};
   if(old){
    if(old.missing!==current.missing)changes.push(r?"Back in the index":"Removed from index");
    else if(r){
     if(old.stage!==current.stage)changes.push(old.stage+" → "+current.stage);
     if(old.source!==current.source)changes.push(current.source?"Opening report updated":"Opening source no longer listed");
    }
   }
   next[id]=old||current;
   return {id,r,current,changes};
  });
  return items;
 }
 function collect(byId,items){
   const snapshot=JSON.parse(localStorage.getItem("nextnearby-snapshot-v1")||"null");
   const alerts=JSON.parse(localStorage.getItem("nextnearby-searches-v1")||"[]");
   const towns=new Set(NextNearbyTowns.read().map(t=>t.slug));
   const tracked=new Set((snapshot?.towns||[]).filter(t=>towns.has(t)));
   const normalize=s=>s==="propsoed"?"proposed":s;
   const updates=new Map();
   function include(id,name,town,source,label,change,value,index){
    if(!updates.has(id))updates.set(id,{id,edits:[],name,town,sources:new Set(),labels:new Set(),changes:new Set()});
    const entry=updates.get(id);
    entry.edits.push({source,value,index});
    entry.sources.add(source);entry.labels.add(label);entry.changes.add(change);
   }
   for(const item of items)for(const change of item.changes)
    include(item.id,item.current.name,item.current.town,"saved","Saved project",change,item.current);
   const rules=alerts.map(({name,filters:f,seen},index)=>({index,name,f,seen,terms:f.query.toLowerCase().trim().split(/\s+/).filter(Boolean)}));
   for(const r of byId.values()){
    const stage=normalize(r.stage);
    function event(old,source,label,index){
     old=normalize(old);
     if(old!==stage)include(r.id,r.name,r.town,source,label,(old||"New match")+" → "+stage,stage,index);
    }
    if(tracked.has(r.slug))event(snapshot.stages[r.id],"town","My Towns");
    let text;
    for(const {index,name,f,seen,terms} of rules){
     if((f.location&&f.location!==r.town)||(f.stage&&normalize(f.stage)!==stage)||
        (f.following&&!towns.has(r.slug))||(f.opening&&!r.opening_source)||
        (f.category&&f.category!==r.group)||(f.type&&!r.business_categories?.includes(f.type)))continue;
     if(terms.length)text??=[r.name,r.description,r.town,r.county,stage].join(" ").toLowerCase();
     if(terms.every(term=>text.includes(term)))event(seen[r.id],"alert","Alert · "+name,index);
    }
   }
   return [...updates.values()];
 }
 return Object.freeze({saved,collect});
})();
