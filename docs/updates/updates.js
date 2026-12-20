"use strict";
// Dates are calendar observation dates; do not infer opening dates or unique developments from event counts.
function digestToday(now=new Date()){
 const parts=new Intl.DateTimeFormat("en-US",{timeZone:"America/New_York",year:"numeric",month:"2-digit",day:"2-digit"}).formatToParts(now);
 const get=k=>parts.find(p=>p.type===k).value;
 return get("year")+"-"+get("month")+"-"+get("day");
}
function digestFilter(rows,filters,today){
 const end=new Date(today+"T00:00:00Z"),start=new Date(end.getTime()-(filters.days-1)*86400000).toISOString().slice(0,10);
 const terms=filters.query.trim().toLowerCase().split(/\s+/).filter(Boolean);
 return rows.filter(r=>r.date>=start&&r.date<=today&&(!filters.kind||r.event===filters.kind)&&(!filters.group||r.group===filters.group)&&(!filters.town||r.slug===filters.town)&&(!filters.following||filters.towns.has(r.slug))&&terms.every(t=>[r.name,r.town,r.stage||""].join(" ").toLowerCase().includes(t)));
}
function digestTotals(rows){
 return {added:rows.filter(r=>r.event==="Record added").length,changed:rows.filter(r=>r.event==="Recorded status changed").length,communities:new Set(rows.map(r=>r.slug)).size};
}
if(typeof document!=="undefined")(async()=>{
 const el=id=>document.getElementById(id),kind=el("update-kind"),group=el("update-group"),follow=el("update-following"),out=el("update-results"),count=el("update-count"),more=el("update-more"),period=el("update-period"),town=el("update-town"),query=el("update-query"),summary=el("update-summary"),freshness=el("update-freshness");
 let rows=[],limit=30;
 function add(p,t,v){const n=document.createElement(t);n.textContent=v;p.append(n);return n}
 function show(){
  const towns=new Set(window.NextNearbyTowns?.read().map(t=>t.slug)||[]);
  const today=digestToday();
  const days=Number(period.value);
  const matches=digestFilter(rows,{days,kind:kind.value,group:group.value,town:town.value,query:query.value,following:follow.checked,towns},today);
  out.replaceChildren();summary.replaceChildren();
  const totals=digestTotals(matches);
  for(const [label,value] of [["New records",totals.added],["Status changes",totals.changed],["Communities with updates",totals.communities]]){const card=add(summary,"article","");add(card,"p",label);add(card,"h3",value.toLocaleString())}
  count.textContent=matches.length.toLocaleString()+" recorded updates"+(follow.checked&&!towns.size?" · Follow communities in My Towns to see their updates.":"");
  if(!matches.length)add(out,"p","No observations match these filters. Try a longer date range or another community. This does not mean no development occurred.");
  for(const r of matches.slice(0,limit)){
   const card=add(out,"article","");add(card,"p",r.date+" · "+r.event);add(card,"h2",r.name);add(card,"p",r.town+" · "+r.group);
   if(r.stage)add(card,"p",(r.previous_stage?r.previous_stage+" → ":"Recorded status: ")+r.stage);
   if(r.group==="business")add(card,"p","Business opening not independently verified");
   if(/^[a-z0-9-]+$/.test(r.slug)){const a=add(card,"a","View town records");a.href="../"+r.slug+"/";const search=add(card,"a","Find project details");search.href="../search/?"+new URLSearchParams({q:r.name,town:r.town});search.style.display="block";}
  }
  more.hidden=limit>=matches.length;
 }
 try{
  const res=await fetch("events.json");if(!res.ok)throw Error("Unavailable");
  const data=await res.json();if(!Array.isArray(data))throw Error("Invalid updates");
  rows=data.filter(r=>r&&typeof r.name==="string"&&typeof r.town==="string"&&typeof r.slug==="string"&&/^[a-z0-9-]+$/.test(r.slug)&&/^\d{4}-\d{2}-\d{2}$/.test(r.date)&&["Record added","Recorded status changed"].includes(r.event)).sort((a,b)=>b.date.localeCompare(a.date));
  freshness.textContent=rows.length?"Latest recorded observation: "+rows[0].date+". Source coverage varies by community.":"No observations are currently published.";
  const places=new Map(rows.map(r=>[r.slug,r.town]));for(const [slug,name] of [...places].sort((a,b)=>a[1].localeCompare(b[1]))){const o=add(town,"option",name);o.value=slug}
  const params=new URLSearchParams(location.search);if(params.has("town")&&/^[a-z0-9-]{1,100}$/.test(params.get("town"))&&!places.has(params.get("town"))){const o=add(town,"option",params.get("town").replaceAll("-"," ")+" (no published updates)");o.value=params.get("town");places.set(o.value,o.textContent)}follow.checked=params.get("following")==="1";if(["7","30","90"].includes(params.get("days")))period.value=params.get("days");if(places.has(params.get("town")))town.value=params.get("town");
  for(const c of [kind,group,follow,period,town])c.addEventListener("change",()=>{limit=30;show()});query.addEventListener("input",()=>{limit=30;show()});
  more.addEventListener("click",()=>{limit+=30;show()});
  window.addEventListener("storage",()=>show());show();
 }catch{count.textContent="Updates could not load. Please try again or browse search."}
})();
