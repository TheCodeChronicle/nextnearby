"use strict";
(async () => {
 const q=document.getElementById("project-query"),cat=document.getElementById("category"),town=document.getElementById("town"),out=document.getElementById("results"),count=document.getElementById("result-count"),more=document.getElementById("more");
 const type=document.getElementById("business-category");
 let rows=[],limit=40;
 function node(tag,value,parent){const n=document.createElement(tag);n.textContent=value;parent.append(n);return n;}
 function show(){
  const terms=q.value.toLowerCase().trim().split(/\s+/).filter(Boolean);
  const matches=rows.filter(r=>(!cat.value||r.group===cat.value)&&(!town.value||r.town===town.value)&&(!type||!type.value||(r.business_categories||[]).includes(type.value))&&terms.every(t=>[r.name,r.description,r.town,r.county,r.stage].join(" ").toLowerCase().includes(t)));
  out.replaceChildren();
  for(const r of matches.slice(0,limit)){
   const card=document.createElement("article");out.append(card);
   node("h2",r.name,card);node("p",r.town+" · "+r.group+" · "+r.stage,card);
   if(type&&r.business_categories?.length){const labels=r.business_categories.map(k=>[...type.options].find(o=>o.value===k)?.textContent||k);node("p","Project type: "+labels.join(", "),card);}
   if(r.opening)node("p",r.opening,card);
   if(r.description)node("p",r.description.slice(0,240)+(r.description.length>240?"…":""),card);
   const a=node("a","View town records",card);
   if(/^[a-z0-9-]+$/.test(r.slug))a.href="../"+r.slug+"/";
  }
  count.textContent=matches.length+" matching records · showing "+Math.min(limit,matches.length);
  more.hidden=limit>=matches.length;
 }
 try{
  const res=await fetch("projects.json");if(!res.ok)throw Error("Unavailable");
  rows=await res.json();
  for(const name of [...new Set(rows.map(r=>r.town))].sort()){const o=node("option",name,town);o.value=name;}
  const params=new URLSearchParams(location.search);q.value=params.get("q")||"";const initial=params.get("category");if(["business","homes","other"].includes(initial))cat.value=initial;const place=params.get("town");if([...town.options].some(o=>o.value===place))town.value=place;
  if(type){const initialType=params.get("type");if([...type.options].some(o=>o.value===initialType)){type.value=initialType;if(initialType)cat.value="business";}type.addEventListener("change",()=>{if(type.value)cat.value="business";limit=40;show();});}
  for(const control of [q,cat,town])control.addEventListener(control===q?"input":"change",()=>{if(control===cat&&type&&cat.value!=="business")type.value="";limit=40;show();});
  more.addEventListener("click",()=>{limit+=40;show();});
  show();
 }catch(e){count.textContent="Search records could not load. Please use the town directory or try again.";}
})();
