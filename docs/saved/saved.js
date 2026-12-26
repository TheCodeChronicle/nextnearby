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
  const article=add(out,"article","");article.className="nn-development-card";
  const stage=String(current.stage||"").toLowerCase();article.dataset.stage=["approved","completed","under construction","proposed","under review"].includes(stage)?stage.replaceAll(" ","-"):"unknown";
  if(r)add(article,"p",({homes:"Housing",business:"Commercial",other:"Other development"})[r.group]||"Development").className="nn-development-kind";
  if(changes.length){
   article.classList.add("has-updates");
   for(const text of changes)add(article,"p",text).className="saved-change";
  }
  if(r)add(add(article,"h2",""),"a",current.name).href="../search/#project="+id;
  else add(article,"h2",current.name);
  if(r){add(article,"p",r.town).className="nn-development-town";add(article,"p",current.stage||"Status unknown").className="nn-development-status";}
  else add(article,"p","Missing from the current index. This does not confirm a closure.");
  if(r?.opening)add(article,"p",r.opening);
  if(current.source)add(article,"a","Opening source").href=current.source;
  const events=Array.isArray(history[id])?history[id]:[];
  if(events.length){
   const details=add(article,"details","");details.className="nn-development-evidence";
   add(details,"summary","Activity history ("+events.length+")");
   for(const e of events)add(details,"p",e.date+" · "+e.event+(e.stage?" · "+(e.previous_stage?e.previous_stage+" → ":"")+e.stage:""));
   add(details,"p","Observation dates are not opening dates.");
  }
  if(r&&/^[a-z0-9-]+$/.test(r.slug)){const link=add(article,"a","View town records");link.href="../"+r.slug+"/";link.className="nn-development-cta";}
  const actions=add(article,"div","");
  if(changes.length)button(actions,"Reviewed",()=>acknowledge([item]));
  button(actions,"Remove",()=>run(()=>{
   NextNearbyFavorites.toggle(id,null,false);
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
   const entries=NextNearbyUpdates.collect(byId,items);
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
  const items=NextNearbyUpdates.saved(byId,ids,seen,next);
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
 function openInbox(){
  if(inbox&&location.hash==="#update-inbox"){
   inbox.open=true;inbox.scrollIntoView({block:"start"});
  }
 }
 openInbox();
 window.addEventListener("hashchange",openInbox);
 async function initialize(){
 try{
  if(!NextNearbyFavorites.read().length&&!localStorage.getItem("nextnearby-searches-v1")&&!localStorage.getItem("nextnearby-snapshot-v1")){
   show();
   function wake(e){
    if(e.newValue&&["nextnearby-saved-v1","nextnearby-searches-v1","nextnearby-snapshot-v1"].includes(e.key)){
     window.removeEventListener("storage",wake);initialize();
    }
   }
   window.addEventListener("storage",wake);
   return;
  }
  const response=await fetch("../search/projects.json");
  if(!response.ok)throw Error();
  const rows=await response.json();
  if(!Array.isArray(rows)||!rows.length||rows.some(r=>!r.id))throw Error();
  byId=new Map(rows.map(r=>[r.id,r]));
  query.oninput=view.onchange=()=>{limit=24;show();};
  review.onclick=()=>acknowledge(visible.filter(i=>i.changes.length));
  more.onclick=()=>{limit+=24;show();};
  show();
  window.addEventListener("nextnearby-town",show);
  window.addEventListener("storage",e=>{if(!e.key||e.key.startsWith("nextnearby-"))show();});
  if(!NextNearbyFavorites.read().length)return;
  try{
   const h=await fetch("../updates/history.json");
   if(h.ok){const data=await h.json();if(data&&typeof data==="object"){history=data;show();}}
  }catch{}
 }catch{count.textContent="Saved developments unavailable. Check browser storage or try again.";}
 }
 await initialize();
})();
