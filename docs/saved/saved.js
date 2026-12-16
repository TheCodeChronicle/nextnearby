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
  add(article,"h2",current.name);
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
  if(!NextNearbyFavorites.read().length){show();return;}
  const response=await fetch("../search/projects.json");
  if(!response.ok)throw Error();
  const rows=await response.json();
  if(!Array.isArray(rows)||!rows.length||rows.some(r=>!r.id))throw Error();
  byId=new Map(rows.map(r=>[r.id,r]));
  query.oninput=view.onchange=()=>{limit=24;show();};
  review.onclick=()=>acknowledge(visible.filter(i=>i.changes.length));
  more.onclick=()=>{limit+=24;show();};
  show();
  try{
   const h=await fetch("../updates/history.json");
   if(h.ok){const data=await h.json();if(data&&typeof data==="object"){history=data;show();}}
  }catch{}
 }catch{count.textContent="Saved developments unavailable. Check browser storage or try again.";}
})();
