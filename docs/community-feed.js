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
function activityRows(rows,mode,previous,reviewed){
 if(mode==="visit")return communityChanges(rows,previous);
 if(mode==="review")return communityChanges(rows,reviewed);
 if(mode==="added")return rows.filter(r=>r.event==="Record added");
 if(mode==="stage")return rows.filter(r=>r.event==="Recorded status changed");
 return rows;
}
function previewRows(matches,unseen,limit=3){
 const score=r=>(unseen.has(communityKey(r))?4:0)+(r.event==="Recorded status changed"?2:0)+(r.group==="business"?1:0);
 const ranked=[...matches].sort((a,b)=>score(b)-score(a)||b.date.localeCompare(a.date));
 const seen=new Set(),places=new Set(),first=[],rest=[];
 for(const r of ranked){
  const id=r.id||communityKey(r);
  if(seen.has(id))continue;
  seen.add(id);
  (places.has(r.slug)?rest:first).push(r);
  places.add(r.slug);
 }
 return first.concat(rest).slice(0,limit);
}
if(typeof document!=="undefined")(()=>{
 const el=id=>document.getElementById(id),scope=el("community-scope"),kind=el("community-kind"),status=el("community-status"),out=el("community-results"),button=el("community-reviewed"),more=el("community-more");
 if(!scope)return;
 const key="nextnearby-community-reviewed-v1";
 const activity=document.createElement("select"),label=document.createElement("label");
 label.htmlFor=activity.id="community-activity";label.textContent="Activity";
 for(const [value,text] of [["all","All updates"],["visit","Since last visit"],["review","Unreviewed"],["added","New records"],["stage","Status changes"]]){
  const option=document.createElement("option");option.value=value;option.textContent=text;activity.append(option);
 }
 kind.after(label,activity);
 const expand=document.createElement("button");
 expand.type="button";expand.id="community-expand";expand.hidden=true;out.after(expand);
 let limit=3;
 const preference="nextnearby-community-type-v1";
 try{const saved=localStorage.getItem(preference);if(["business","homes","other"].includes(saved))kind.value=saved}catch{}
 let rows=[],reviewed=null,loaded=false,visible=[],openings=[],manual=false;
 const spotlight=document.createElement("div");
 spotlight.className="community-spotlight";out.before(spotlight);
 const visitKey="nextnearby-community-visit-v1";let previous=null;try{const v=JSON.parse(localStorage.getItem(visitKey)||"null");if(Array.isArray(v)&&v.every(x=>typeof x==="string"))previous=new Set(v)}catch{}
 function read(){try{const raw=JSON.parse(localStorage.getItem(key)||"null");return Array.isArray(raw)&&raw.every(x=>typeof x==="string")?new Set(raw):null}catch{return null}}
 function write(){try{const next=new Set([...(read()||[]),...visible.map(communityKey)]);const retained=rows.map(communityKey).filter(k=>next.has(k));localStorage.setItem(key,JSON.stringify(retained));reviewed=new Set(retained);return true}catch{return false}}
 const towns=()=>new Set(window.NextNearbyTowns?.read().map(t=>t.slug)||[]);
 const add=(p,t,v)=>{const n=document.createElement(t);n.textContent=v;p.append(n);return n};
 function show(){
  if(!loaded)return;
  const followed=towns(),base=communityFilter(rows,{scope:scope.value,kind:kind.value,towns:followed});
  const matches=activityRows(base,activity.value,previous,reviewed),changes=communityChanges(matches,reviewed),unseen=new Set(changes.map(communityKey));
  const since=previous===null?null:base.filter(r=>!previous.has(communityKey(r))).length;
  out.replaceChildren();
  status.textContent=scope.value==="following"&&!followed.size?"Follow towns to personalize this feed.":matches.length.toLocaleString()+" recorded updates in the last 30 days"+(reviewed!==null?" · "+changes.length+" unreviewed":" · Recent activity");
  if(since!==null)status.textContent+=" · "+since+" new since previous homepage visit";
  const filtered=activity.value!=="all";
  visible=filtered?matches.slice(0,limit):previewRows(matches,unseen,limit);
  const count=filtered?matches.length:new Set(matches.map(r=>r.id||communityKey(r))).size;
  expand.hidden=visible.length>=count;
  expand.textContent="Show more ("+Math.max(0,count-visible.length)+" remaining)";
  if(activity.value==="visit"&&previous===null)status.textContent="No earlier visit saved on this device. Return after new records are published to compare.";
  if(activity.value==="review"&&reviewed===null)status.textContent="Mark some updates reviewed first to start this list.";
  if(filtered&&matches.length)status.textContent="Showing "+visible.length+" of "+matches.length+" matching updates · Last 30 days";
  spotlight.replaceChildren();spotlight.hidden=true;
  if(!filtered&&scope.value==="following"&&(!kind.value||kind.value==="business")){
   const item=openings.find(x=>followed.has(x.slug)&&/^[a-z0-9-]+$/.test(x.id));
   if(item){
    spotlight.hidden=false;
    add(spotlight,"small","BUSINESS WATCH · "+item.town);
    add(spotlight,"a",item.name+" ↗").href="businesses/"+item.id+"/";
    add(spotlight,"span",item.status==="coming_soon"?"Listed as coming soon":"Announced · opening date not confirmed");
   }
  }
  for(const r of visible){
   const a=add(out,"article","");a.className="community-item";
   const meta=add(a,"small",r.date+" · "+r.event+(unseen.has(communityKey(r))?" · New to you":""));if(unseen.has(communityKey(r)))meta.className="community-new";
   add(a,"h3",r.name);add(a,"p",r.town+" · "+({business:"Commercial",homes:"Housing",other:"Other development"}[r.group]));
   if(r.stage)add(a,"p",(r.previous_stage?r.previous_stage+" → ":"Recorded status: ")+r.stage);
   if(r.group==="business")add(a,"p","A recorded development update does not confirm a business opening.");
   const target=/^[a-f0-9]{32}$/.test(r.id)?(r.detail?"project/"+r.id+"/":"search/#project="+r.id):r.slug+"/";
   add(a,"a","View record →").href=target;
  }
  if(!matches.length&&!(activity.value==="visit"&&previous===null)&&!(activity.value==="review"&&reviewed===null))add(out,"p","No matching published observations. Try all communities or another development type; records may be incomplete.");
  more.href="updates/?"+new URLSearchParams({days:"30",...(kind.value?{group:kind.value}:{}),...(scope.value==="following"?{following:"1"}:{})});
  button.textContent="Mark shown updates reviewed";
  button.hidden=!visible.some(r=>!reviewed?.has(communityKey(r)));
 }
 scope.value=towns().size?"following":"all";reviewed=read();
 function reset(){limit=3;show()}
 scope.addEventListener("change",()=>{manual=true;reset()});
 kind.addEventListener("change",()=>{try{localStorage.setItem(preference,kind.value)}catch{}reset()});
 activity.addEventListener("change",reset);
 expand.addEventListener("click",()=>{limit+=6;show()});
 function reconcile(){
  if(!manual)scope.value=towns().size?"following":"all";
  reviewed=read();show();
 }
 // The generated feed script can precede my-towns.js in deferred script order.
 document.addEventListener("DOMContentLoaded",reconcile,{once:true});
 window.addEventListener("nextnearby-town",reconcile);
 window.addEventListener("storage",e=>{if(!e.key||e.key===key||e.key==="nextnearby-followed-towns-v1")reconcile()});
 window.addEventListener("pageshow",e=>{if(e.persisted)reconcile()});
 // Load the optional spotlight only when a followed-town business view needs it.
 let openingRequest=null,openingsReady=false;
 function loadOpenings(){
  if(openingsReady||openingRequest||scope.value!=="following"||!towns().size||(kind.value&&kind.value!=="business")||activity.value!=="all")return;
  openingRequest=fetch("updates/opening-cards.json",{cache:"no-cache"}).then(r=>{if(!r.ok)throw Error();return r.json()}).then(data=>{
   if(!Array.isArray(data))throw Error();openings=data;openingsReady=true;show();
  }).catch(()=>{}).finally(()=>{openingRequest=null});
 }
 button.addEventListener("click",()=>{if(write())show();else status.textContent="Unable to save reviewed updates on this device."});
 let feedRequest=null;
 function loadFeed(){
  if(loaded||feedRequest)return;
  status.textContent="Loading recorded updates…";
  feedRequest=fetch("updates/events.json",{cache:"no-cache"}).then(r=>{if(!r.ok)throw Error();return r.json()}).then(data=>{
   if(!Array.isArray(data))throw Error();rows=communityEvents(data,communityToday());loaded=true;show();loadOpenings();
   try{localStorage.setItem(visitKey,JSON.stringify(rows.map(communityKey)))}catch{}
  }).catch(()=>{status.textContent="The feed could not load. Change a filter to retry, or browse all updates and business records.";}).finally(()=>{feedRequest=null});
 }
 function activate(){loadFeed();if(loaded)loadOpenings()}
 for(const control of [scope,kind,activity])control.addEventListener("change",activate);
 window.addEventListener("nextnearby-town",()=>{if(loaded)loadOpenings()});
 document.addEventListener("DOMContentLoaded",()=>{if(loaded)loadOpenings()},{once:true});
 const section=el("community-feed");
 // Mobile layout wraps the feed in a collapsed details panel after this script initializes.
 // Resolve the current panel on every interaction: responsive layout moves the section
 // between its desktop position and the mobile details element.
 function connectPanel(){
  if(section?.closest("details")?.open)activate();
 }
 document.addEventListener("toggle",e=>{
  if(e.target===section?.closest("details")&&e.target.open)activate();
 },true);
 // Native summary activation is also a fallback for delayed/coalesced WebKit toggle events.
 document.addEventListener("click",e=>{
  const panel=section?.closest("details");
  if(panel&&!panel.open&&e.target.closest?.("summary")?.parentElement===panel)activate();
 });
 if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",connectPanel,{once:true});
 else connectPanel();
 // On mobile, a collapsed panel may be opened before observer delivery. Observe the
 // panel state as well as intersection so native layout changes cannot strand the feed.
 if(section&&typeof MutationObserver==="function"){
  const observer=new MutationObserver(()=>{if(section.closest("details")?.open){observer.disconnect();activate()}});
  const main=section.closest("main");
  if(main)observer.observe(main,{subtree:true,childList:true,attributes:true,attributeFilter:["open"]});
 }
 if(section&&typeof IntersectionObserver==="function"){
  status.textContent="Recent updates load as you approach this section.";
  const observer=new IntersectionObserver(entries=>{
   if(entries.some(e=>e.isIntersecting)){observer.disconnect();activate()}
  },{rootMargin:"300px"});
  observer.observe(section);
  section.addEventListener("focusin",()=>{observer.disconnect();activate()},{once:true});
 }else activate();
})();
