"use strict";
function communityToday(now=new Date()){
 const parts=new Intl.DateTimeFormat("en-US",{timeZone:"America/New_York",year:"numeric",month:"2-digit",day:"2-digit"}).formatToParts(now);
 return ["year","month","day"].map(k=>parts.find(p=>p.type===k).value).join("-");
}
function communityEvents(rows,today){
 const start=new Date(Date.parse(today+"T00:00:00Z")-29*86400000).toISOString().slice(0,10);
 const seen=new Set();
 return rows.filter(r=>r&&typeof r.name==="string"&&typeof r.town==="string"&&typeof r.slug==="string"&&/^[a-z0-9-]{1,100}$/.test(r.slug)&&typeof r.date==="string"&&/^\d{4}-\d{2}-\d{2}$/.test(r.date)&&r.date>=start&&r.date<=today&&["Record added","Recorded status changed"].includes(r.event)&&["business","homes","other"].includes(r.group)).sort((a,b)=>b.date.localeCompare(a.date)||a.slug.localeCompare(b.slug)||a.name.localeCompare(b.name)).filter(r=>{const k=communityKey(r);if(seen.has(k))return false;seen.add(k);return true;});
}
function communityKey(r){return JSON.stringify([r.date,r.slug,r.name,r.event,r.stage||"",r.previous_stage||""]);}
function communityFilter(rows,{scope,kind,towns}){
 return rows.filter(r=>(scope!=="following"||towns.has(r.slug))&&(!kind||r.group===kind));
}
function communityChanges(rows,reviewed){return reviewed===null?[]:rows.filter(r=>!reviewed.has(communityKey(r)));}
if(typeof document!=="undefined")(()=>{
 const el=id=>document.getElementById(id),scope=el("community-scope"),kind=el("community-kind"),status=el("community-status"),out=el("community-results"),button=el("community-reviewed"),more=el("community-more");
 if(!scope)return;
 const key="nextnearby-community-reviewed-v1";
 let rows=[],reviewed=null,loaded=false;
 const visitKey="nextnearby-community-visit-v1";let previous=null;try{const v=JSON.parse(localStorage.getItem(visitKey)||"null");if(Array.isArray(v)&&v.every(x=>typeof x==="string"))previous=new Set(v)}catch{}
 function read(){try{const raw=JSON.parse(localStorage.getItem(key)||"null");return Array.isArray(raw)&&raw.every(x=>typeof x==="string")?new Set(raw):null}catch{return null}}
 function write(){try{const matches=communityFilter(rows,{scope:scope.value,kind:kind.value,towns:towns()});const next=new Set([...(reviewed||[]),...matches.map(communityKey)]);const retained=rows.map(communityKey).filter(k=>next.has(k));localStorage.setItem(key,JSON.stringify(retained));reviewed=new Set(retained);return true}catch{return false}}
 const towns=()=>new Set(window.NextNearbyTowns?.read().map(t=>t.slug)||[]);
 const add=(p,t,v)=>{const n=document.createElement(t);n.textContent=v;p.append(n);return n};
 function show(){
  if(!loaded)return;
  const followed=towns(),matches=communityFilter(rows,{scope:scope.value,kind:kind.value,towns:followed}),changes=communityChanges(matches,reviewed),unseen=new Set(changes.map(communityKey));
  const since=previous===null?null:matches.filter(r=>!previous.has(communityKey(r))).length;
  out.replaceChildren();
  status.textContent=scope.value==="following"&&!followed.size?"Follow towns to personalize this feed.":matches.length.toLocaleString()+" recorded updates in the last 30 days"+(reviewed!==null?" · "+changes.length+" unreviewed":" · First visit: recent activity");
  if(since!==null)status.textContent+=" · "+since+" new since previous homepage visit";
  const ordered=[...changes,...matches.filter(r=>!unseen.has(communityKey(r)))];
  for(const r of ordered.slice(0,6)){
   const a=add(out,"article","");a.className="community-item";
   const meta=add(a,"small",r.date+" · "+r.event+(unseen.has(communityKey(r))?" · New to you":""));if(unseen.has(communityKey(r)))meta.className="community-new";
   add(a,"h3",r.name);add(a,"p",r.town+" · "+({business:"Commercial",homes:"Housing",other:"Other development"}[r.group]));
   if(r.stage)add(a,"p",(r.previous_stage?r.previous_stage+" → ":"Recorded status: ")+r.stage);
   if(r.group==="business")add(a,"p","A recorded development update does not confirm a business opening.");
   add(a,"a","Find project and source records").href="search/?"+new URLSearchParams({q:r.name,town:r.town});
  }
  if(!matches.length)add(out,"p","No matching published observations. Try all communities or another development type; records may be incomplete.");
  more.href="updates/?"+new URLSearchParams({days:"30",...(scope.value==="following"?{following:"1"}:{})});
  button.hidden=!rows.length||!matches.length||(reviewed!==null&&!changes.length);
 }
 scope.value=towns().size?"following":"all";reviewed=read();
 scope.addEventListener("change",show);kind.addEventListener("change",show);
 window.addEventListener("nextnearby-town",show);window.addEventListener("storage",()=>{reviewed=read();show()});
 button.addEventListener("click",()=>{if(write())show();else status.textContent="Unable to save reviewed updates on this device."});
 fetch("updates/events.json",{cache:"no-cache"}).then(r=>{if(!r.ok)throw Error();return r.json()}).then(data=>{if(!Array.isArray(data))throw Error();rows=communityEvents(data,communityToday());loaded=true;show();try{localStorage.setItem(visitKey,JSON.stringify(rows.map(communityKey)))}catch{}}).catch(()=>{status.textContent="The feed could not load. You can still browse all updates and business records.";});
})();
