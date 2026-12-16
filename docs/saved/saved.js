"use strict";
(async()=>{
 const el=id=>document.getElementById(id);
 const out=el("saved-results"),count=el("saved-count"),query=el("saved-query");
 const view=el("saved-view"),review=el("mark-reviewed"),more=el("saved-more");
 const key="nextnearby-reviewed-v1";
 let limit=24,history={},byId=new Map(),visible=[];
 function add(parent,tag,text){
  const node=document.createElement(tag);node.textContent=text;parent.append(node);return node;
 }
 function button(parent,label,action){
  const b=add(parent,"button",label);b.type="button";b.onclick=action;
 }
 function read(){
  const stored=JSON.parse(localStorage.getItem(key)||"{}");
  if(!stored||typeof stored!=="object"||Array.isArray(stored))throw Error();
  return stored;
 }
 function save(data){localStorage.setItem(key,JSON.stringify(data));}
 function run(action){
  try{action();show();}
  catch{count.textContent="Could not update reviews. Check browser storage.";}
 }
 function acknowledge(items){
  run(()=>{
   const seen=read(),ids=new Set(NextNearbyFavorites.read());
   for(const item of items)if(ids.has(item.id))seen[item.id]=item.current;
   save(seen);
  });
 }
 function card(item){
  const {id,r,changes,current}=item;
  const article=add(out,"article","");
  if(changes.length){
   article.className="has-updates";
   for(const text of changes)add(article,"p",text).className="saved-change";
  }
  if(r)add(add(article,"h2",""),"a",current.name).href="../search/#project="+id;
  else add(article,"h2",current.name);
  add(article,"p",r?r.town+" · "+current.stage:"Missing from the current index. This does not confirm a closure.");
  if(r?.opening)add(article,"p",r.opening);
  if(current.source)add(article,"a","Opening source").href=current.source;
  const events=Array.isArray(history[id])?history[id]:[];
  if(events.length){
   const details=add(article,"details","");
   add(details,"summary","Activity history ("+events.length+")");
   for(const e of events)add(details,"p",e.date+" · "+e.event+(e.stage?" · "+(e.previous_stage?e.previous_stage+" → ":"")+e.stage:""));
   add(details,"p","Observation dates are not opening dates.");
  }
  if(r&&/^[a-z0-9-]+$/.test(r.slug))add(article,"a","View town records").href="../"+r.slug+"/";
  const actions=add(article,"div","");
  if(changes.length)button(actions,"Reviewed",()=>acknowledge([item]));
  button(actions,"Remove",()=>run(()=>{
   if(NextNearbyFavorites.has(id))NextNearbyFavorites.toggle(id);
   const seen=read();delete seen[id];save(seen);
  }));
 }
 const inbox=el("update-inbox"),feed=el("update-feed"),filter=el("update-filter");
 let feedLimit=10;
 const reviewKeys=[key,"nextnearby-snapshot-v1","nextnearby-searches-v1"];
 const state=()=>reviewKeys.map(k=>localStorage.getItem(k));
 function commit(before,after){
  if(state().some((v,i)=>v!==before[i]))throw Error("Stale data");
  const write=(i,v)=>v===null?localStorage.removeItem(reviewKeys[i]):localStorage.setItem(reviewKeys[i],v);
  const changed=[];
  try{
   after.forEach((v,i)=>{if(v!==before[i]){write(i,v);changed.push(i);}});
  }catch(error){
   for(const i of changed.reverse())write(i,before[i]);
   throw error;
  }
 }
 function markUpdates(entries,before){
  const message=el("review-note"),undo=el("undo-review");
  undo.hidden=true;
  try{
   const values=before.map(v=>JSON.parse(v));
   const touched=new Set();
   for(const entry of entries){
    for(const edit of entry.edits){
     if(filter.value!=="all"&&edit.source!==filter.value)continue;
     const i=edit.source==="saved"?0:edit.source==="town"?1:2;
     const target=i===0?values[0]:i===1?values[1].stages:values[2][edit.index].seen;
     target[entry.id]=edit.value;
     touched.add(i);
    }
   }
   const after=before.map((v,i)=>touched.has(i)?JSON.stringify(values[i]):v);
   commit(before,after);
   show();
   message.textContent=entries.length+" project"+(entries.length===1?"":"s")+" reviewed.";
   undo.hidden=false;
   undo.onclick=()=>{
    undo.hidden=true;
    try{commit(after,before);show();message.textContent="Review undone.";}
    catch{message.textContent="Could not undo. Check for newer changes or storage limits.";}
   };
  }catch{
   message.textContent="Could not save reviews. Refresh and check browser storage.";
  }
 }
 function renderUpdates(items){
  if(!inbox)return;
  try{
   const before=state();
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
   const entries=[...updates.values()];
   el("update-total").textContent=entries.length? " · "+entries.length:"";
   const selected=entries.filter(x=>filter.value==="all"||x.sources.has(filter.value));
   feed.replaceChildren();
   if(!selected.length)add(feed,"p","No changes in this view.");
   const batch=selected.slice(0,feedLimit);
   const scope={all:"all sources",town:"My Towns",alert:"search alerts",saved:"saved projects"}[filter.value];
   const bulk=el("review-visible");
   bulk.hidden=!batch.length;
   bulk.textContent="Review shown ("+batch.length+") · "+scope;
   bulk.onclick=()=>markUpdates(batch,before);
   for(const item of batch){
    const row=add(feed,"div","");
    add(row,"small",[...item.labels].join(" / "));
    const a=add(row,"a",item.name);
    a.href="../search/#project="+item.id;
    add(row,"p",[item.town,...item.changes].filter(Boolean).join(" · "));
    button(row,"Mark reviewed · "+scope,()=>markUpdates([item],before));
   }
   el("update-next").hidden=selected.length<=feedLimit;
   el("update-next").onclick=()=>{feedLimit+=10;renderUpdates(items);};
   filter.onchange=()=>{feedLimit=10;renderUpdates(items);};
  }catch{
   feed.textContent="Updates unavailable. Check device storage.";
  }
 }
 function show(){
  const ids=NextNearbyFavorites.read(),seen=read(),next={};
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
  let writable=true;
  if(JSON.stringify(seen)!==JSON.stringify(next)){
   try{save(next);}catch{writable=false;}
  }
  renderUpdates(items);
  const term=query.value.trim().toLowerCase();
  const matches=items.filter(({current:c,changes})=>
   (c.name+" "+c.town).toLowerCase().includes(term)&&
   (view.value==="all"||view.value==="changed"&&changes.length||
    view.value==="opening"&&c.source||view.value==="missing"&&c.missing));
  matches.sort((a,b)=>Number(!!b.changes.length)-Number(!!a.changes.length));
  visible=matches.slice(0,limit);
  out.replaceChildren();
  visible.forEach(card);
  count.textContent=ids.length?ids.length+" saved · "+items.filter(i=>i.changes.length).length+
   " changed · showing "+visible.length+" of "+matches.length+" matches":"No saved developments yet. Use Save on any search result.";
  if(!writable)count.textContent+=" Tracking unavailable. Check device storage.";
  review.disabled=!visible.some(i=>i.changes.length);
  more.hidden=matches.length<=limit;
 }
 try{
  if(!NextNearbyFavorites.read().length&&!localStorage.getItem("nextnearby-searches-v1")&&!localStorage.getItem("nextnearby-snapshot-v1")){show();return;}
  const response=await fetch("../search/projects.json");
  if(!response.ok)throw Error();
  const rows=await response.json();
  if(!Array.isArray(rows)||!rows.length||rows.some(r=>!r.id))throw Error();
  byId=new Map(rows.map(r=>[r.id,r]));
  query.oninput=view.onchange=()=>{limit=24;show();};
  review.onclick=()=>acknowledge(visible.filter(i=>i.changes.length));
  more.onclick=()=>{limit+=24;show();};
  show();
  window.addEventListener("storage",e=>{if(!e.key||e.key.startsWith("nextnearby-"))show();});
  if(!NextNearbyFavorites.read().length)return;
  try{
   const h=await fetch("../updates/history.json");
   if(h.ok){const data=await h.json();if(data&&typeof data==="object"){history=data;show();}}
  }catch{}
 }catch{count.textContent="Saved developments unavailable. Check browser storage or try again.";}
})();
