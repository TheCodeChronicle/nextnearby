"use strict";
(async () => {
 const q=document.getElementById("project-query"),cat=document.getElementById("category"),town=document.getElementById("town"),out=document.getElementById("results"),count=document.getElementById("result-count"),more=document.getElementById("more");
 const type=document.getElementById("business-category");
 const following=document.getElementById("following-only");
 let rows=[],limit=40, index=[], filtered=[];
 const byId=id=>document.getElementById(id);
 function rank(key,target){
  const counts=new Map();
  for(const r of filtered)counts.set(r[key],(counts.get(r[key])||0)+1);
  const list=[...counts].sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0]));
  target.replaceChildren();
  for(const [name,n] of list.slice(0,6)){
   const line=node("div","",target);
   node("span",name,line);node("strong",n.toLocaleString(),line);
   const bar=node("meter","",line);bar.max=list[0][1];bar.value=n;bar.setAttribute("aria-label",name);
  }
 }
 function insights(){
  if(!byId("intel")?.open)return;
  byId("metrics").textContent=filtered.length.toLocaleString()+" records · "+filtered.filter(r=>r.group==="business").length.toLocaleString()+" business · "+filtered.filter(r=>r.group==="homes").length.toLocaleString()+" housing";
  rank("town",byId("locations"));rank("stage",byId("stages"));
 }
 function updates(){
  const out=byId("updates"),save=byId("snapshot"),clear=byId("forget");
  if(!out||!window.NextNearbyTowns)return;
  const key="nextnearby-snapshot-v1";
  function refresh(action){
   try{
    const towns=new Set(NextNearbyTowns.read().map(t=>t.slug));
    const current=rows.filter(r=>towns.has(r.slug)&&r.id);
    if(action==="clear")localStorage.removeItem(key);
    if(action==="save"&&current.length)localStorage.setItem(key,JSON.stringify({
     towns:[...new Set(current.map(r=>r.slug))],stages:Object.fromEntries(current.map(r=>[r.id,r.stage]))
    }));
    const old=JSON.parse(localStorage.getItem(key)||"null");
    clear.hidden=!old;
    save.disabled=!current.length;
    save.textContent=old?"Mark all current records as seen":"Start tracking";
    out.replaceChildren();
    if(!current.length){out.textContent="Follow towns with available records from Discover to get updates.";return;}
    if(!old){out.textContent="Ready to track "+current.length+" records.";return;}
    const changes=current.filter(r=>old.towns.includes(r.slug)&&old.stages[r.id]!==r.stage);
    node("p",changes.length+" updates since your last snapshot"+(changes.length>20?" · first 20 shown":""),out);
    if(current.some(r=>!old.towns.includes(r.slug)))node("p","Mark as seen to include newly followed towns.",out);
    for(const r of changes.slice(0,20)){
     const line=node("p",r.town+" · "+(old.stages[r.id]||"New record")+" → "+r.stage+" · ",out);
     node("a",r.name,line).href="?"+new URLSearchParams({town:r.town,q:r.name});
    }
   }catch{out.textContent="Snapshot unavailable. Check device storage or clear the snapshot.";clear.hidden=false;}
  }
  save.onclick=()=>refresh("save");clear.onclick=()=>refresh("clear");refresh();
 }
 function node(tag,value,parent){const n=document.createElement(tag);n.textContent=value;parent.append(n);return n;}
 function show(){
  const terms=q.value.toLowerCase().trim().split(/\s+/).filter(Boolean);
  const followed=new Set(following?.checked&&window.NextNearbyTowns?NextNearbyTowns.read().map(t=>t.slug):[]);
  const matches=rows.filter((r,i)=>(!following?.checked||followed.has(r.slug))&&(!cat.value||r.group===cat.value)&&(!town.value||r.town===town.value)&&(!type||!type.value||(r.business_categories||[]).includes(type.value))&&terms.every(t=>index[i].includes(t)));
  filtered=matches;insights();
  out.replaceChildren();
  for(const r of matches.slice(0,limit)){
   const card=document.createElement("article");out.append(card);
   node("h2",r.name,card);node("p",r.town+" · "+r.group+" · "+r.stage,card);
   if(type&&r.business_categories?.length){const labels=r.business_categories.map(k=>[...type.options].find(o=>o.value===k)?.textContent||k);node("p","Project type: "+labels.join(", "),card);}
   if(r.opening)node("p",r.opening,card);
   if(typeof r.opening_source==="string"&&/^https:\/\//i.test(r.opening_source))node("a","Opening source",card).href=r.opening_source;
   if(r.description)node("p",r.description.slice(0,240)+(r.description.length>240?"…":""),card);
   if(r.id&&window.NextNearbyFavorites){const save=node("button","",card);save.type="button";save.className="save-project";const sync=()=>{const active=NextNearbyFavorites.has(r.id);save.textContent=active?"♥ Saved":"♡ Save";save.setAttribute("aria-pressed",String(active));};sync();save.addEventListener("click",()=>{try{NextNearbyFavorites.toggle(r.id);sync();const feedback=document.getElementById("save-feedback");if(feedback)feedback.textContent=NextNearbyFavorites.has(r.id)?"Development saved on this device.":"Development removed from Saved.";}catch(e){const feedback=document.getElementById("save-feedback");if(feedback)feedback.textContent="Unable to save on this device. Check browser storage settings.";}});}
   const a=node("a","View town records",card);
   if(/^[a-z0-9-]+$/.test(r.slug))a.href="../"+r.slug+"/";
  }
  count.textContent=matches.length+" matching records · showing "+Math.min(limit,matches.length);
  more.hidden=limit>=matches.length;
 }
 try{
  const res=await fetch("projects.json");if(!res.ok)throw Error("Unavailable");
  rows=await res.json();
  index=rows.map(r=>[r.name,r.description,r.town,r.county,r.stage].join(" ").toLowerCase());
  byId("intel")?.addEventListener("toggle",insights);
  updates();
  for(const name of [...new Set(rows.map(r=>r.town))].sort()){const o=node("option",name,town);o.value=name;}
  const params=new URLSearchParams(location.search);q.value=params.get("q")||"";const initial=params.get("category");if(["business","homes","other"].includes(initial))cat.value=initial;const place=params.get("town");if([...town.options].some(o=>o.value===place))town.value=place;
  if(type){const initialType=params.get("type");if([...type.options].some(o=>o.value===initialType)){type.value=initialType;if(initialType)cat.value="business";}type.addEventListener("change",()=>{if(type.value)cat.value="business";limit=40;show();});}
  for(const control of [q,cat,town])control.addEventListener(control===q?"input":"change",()=>{if(control===cat&&type&&cat.value!=="business")type.value="";limit=40;show();});
  if(following){following.checked=params.get("following")==="1";following.addEventListener("change",()=>{limit=40;show();});}
  more.addEventListener("click",()=>{limit+=40;show();});
  show();
 }catch(e){count.textContent="Search records could not load. Please use the town directory or try again.";}
})();
