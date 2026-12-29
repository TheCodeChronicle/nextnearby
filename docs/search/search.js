"use strict";
(async () => {
 const fold=value=>value.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();
 const keywords={
  homes:"housing vivienda viviendas casas residencial", business:"commercial negocio negocios comercio comercial",
  restaurants:"restaurants restaurante restaurantes",coffee:"coffee cafe cafeteria panaderia",grocery:"grocery supermercado abarrotes",
  retail:"retail tiendas compras",health:"healthcare salud clinica",fitness:"fitness gimnasio",entertainment:"entertainment entretenimiento",
  auto:"automotive automotriz autos",hotels:"hotels hoteles",services:"services servicios",industrial:"industrial industria oficinas"
 };
 const q=document.getElementById("project-query"),cat=document.getElementById("category"),town=document.getElementById("town"),out=document.getElementById("results"),count=document.getElementById("result-count"),more=document.getElementById("more");
 const type=document.getElementById("business-category");
 const categoryLabels=new Map(Array.from(type?.options||[],o=>[o.value,o.dataset.nnOriginal||o.textContent]));
 const opening=document.getElementById("opening-only");
 const following=document.getElementById("following-only");
 let rows=[],limit=40, index=[], filtered=[];
 const byId=id=>document.getElementById(id);
 const stage=byId("stage-filter"),left=byId("compare-a"),right=byId("compare-b");
 let cohort=[];
 const normalizeStage=value=>value==="propsoed"?"proposed":value;
 const measure=byId("compare-measure"),dimension=byId("compare-dimension"),download=byId("compare-download");
 function compare(){
  const target=byId("comparison");
  if(!target||!left||!right)return;
  target.replaceChildren();
  if(download)download.disabled=true;
  if(!left.value||!right.value||left.value===right.value){
   target.textContent="Choose two different locations.";
   return;
  }
  const locations=[left.value,right.value];
  const groups=locations.map(place=>cohort.filter(r=>r.town===place));
  const stages=dimension?.value==="stage";
  const percent=measure?.value==="share";
  const fields=stages?[...new Set(rows.map(r=>r.stage))].sort().map(s=>[s[0].toUpperCase()+s.slice(1),s]):
    [["Business","business"],["Housing","homes"],["Other","other"]];
  const title=stages?"Stage":"Category";
  const table=node("table","",target);
  const header=node("tr","",node("thead","",table));
  for(const label of [title,...locations])node("th",label,header).scope="col";
  const body=node("tbody","",table);
  const data=[[title,...locations]];
  for(const [label,key] of [["Total",""],...fields]){
   const row=node("tr","",body);
   node("th",label,row).scope="row";
   const values=[label];
   for(const records of groups){
    const n=key?records.filter(r=>r[stages?"stage":"group"]===key).length:records.length;
    const ratio=records.length?n/records.length:null;
    const share=percent&&key;
    const value=share?(ratio===null?"—":(100*ratio).toFixed(1)+"%"):n.toLocaleString();
    const cell=node("td",value,row);
    if(key&&ratio!==null){
     const meter=node("meter","",cell);
     meter.max=1;meter.value=ratio;
     meter.setAttribute("aria-hidden","true");
     cell.title=n+" of "+records.length+" records";
    }
    values.push(share?value:n);
   }
   data.push(values);
  }
  node("p","Bars show the share of matching records in each location. Totals are counts. A dash means no matching records.",target);
  if(!download)return;
  download.disabled=false;
  download.onclick=()=>{
   const f=currentFilters();
   const meta=[["NextNearby Intelligence","Municipal record summary"],
    ["Generated UTC",new Date().toISOString()],["Measure",percent?"Share within location":"Count"],
    ["Query",f.query],["Category",f.category],["Business type",f.type],["Stage",f.stage],
    ["Opening reports only",f.opening?"Yes":"No"],["Followed towns only",f.following?"Yes":"No"],["Coverage","May overlap. Not proof of openings."],[]];
   function csv(value){
    let s=String(value).replace(/[\r\n\t]/g," ");
    if(/^[\s\u0000-\u001f]*[=+@-]/.test(s))s="'"+s;
    return '"'+s.replaceAll('"','""')+'"';
   }
   const text=[...meta,...data].map(row=>row.map(csv).join(",")).join("\r\n");
   const link=document.createElement("a");
   link.href=URL.createObjectURL(new Blob(["\ufeff",text],{type:"text/csv;charset=utf-8"}));
   link.download="NextNearby-comparison.csv";
   link.click();
   setTimeout(()=>URL.revokeObjectURL(link.href),30000);
  };
 }
 for(const control of [dimension,measure])if(control)control.onchange=compare;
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
 const eventSelect=byId("trend-event"),spanSelect=byId("trend-span"),summary=byId("trend-summary");
 const chart=byId("trend-chart"),detail=byId("trend-detail"),retry=byId("trend-retry");
 let historyData=null,loading=false,failed=false;
 async function loadHistory(){
  if(loading||failed)return;
  loading=true;
  summary.textContent="Loading milestone dates…";
  try{
   const response=await fetch("milestones.json",{cache:"no-cache"});
   if(!response.ok)throw Error();
   const data=await response.json();
   if(!/^\d{4}-\d{2}-\d{2}$/.test(data.as_of)||!data.months||
      Object.keys(data.months).length!==rows.length||
      rows.some(r=>!Object.hasOwn(data.months,r.id)||!data.months[r.id]))throw Error();
   historyData=data;
   drawHistory();
  }catch{
   failed=true;historyData=null;chart.replaceChildren();detail.replaceChildren();
   summary.textContent="Milestone data unavailable or out of sync. Search and comparisons are still available.";
   retry.hidden=false;
  }finally{loading=false;}
 }
 function drawHistory(){
  if(!summary)return;
  if(!historyData){loadHistory();return;}
  chart.replaceChildren();detail.replaceChildren();
  const [year,month]=historyData.as_of.split("-").map(Number);
  const period=Number(spanSelect.value),event=eventSelect.value;
  const buckets=new Map();
  const label=new Intl.DateTimeFormat("en-US",{month:"short",year:"numeric",timeZone:"UTC"});
  for(let i=period*2;i>0;i--){
   const start=new Date(Date.UTC(year,month-1-i,1));
   buckets.set(start.toISOString().slice(0,7),{label:label.format(start),projects:[]});
  }
  let dated=0;
  for(const row of filtered){
   const key=historyData.months[row.id][event];
   if(key)dated++;
   buckets.get(key)?.projects.push(row);
  }
  const bins=[...buckets.values()],recent=bins.slice(period);
  const total=items=>items.reduce((sum,b)=>sum+b.projects.length,0);
  const count=total(recent),previous=total(bins.slice(0,period));
  summary.textContent=dated.toLocaleString()+" of "+filtered.length.toLocaleString()+
   " matches have a date for this milestone across all years. Index dated "+historyData.as_of+".";
  if(!dated)return;
  const stats=node("div","",chart);stats.className="trend-stats";
  for(const [items,n] of [[recent,count],[bins.slice(0,period),previous]]){
   const cell=node("div","",stats);
   node("strong",n.toLocaleString(),cell);
   node("span",items[0].label+" – "+items.at(-1).label,cell);
  }
  if(!count){
   node("p","No recorded milestones in these full months.",chart);
   return;
  }
  node("p","Select a month to review matching records.",chart);
  const peak=Math.max(...recent.map(b=>b.projects.length));
  for(const bin of recent){
   const n=bin.projects.length;
   const button=node("button","",chart);
   button.type="button";button.className="trend-row";button.disabled=!n;
   button.setAttribute("aria-pressed","false");
   node("span",bin.label,button);
   const bar=node("meter","",button);bar.max=peak;bar.value=n;bar.setAttribute("aria-hidden","true");
   node("strong",n.toLocaleString(),button);
   button.onclick=()=>{
    const close=button.getAttribute("aria-pressed")==="true";
    for(const b of chart.querySelectorAll("button"))b.setAttribute("aria-pressed","false");
    detail.replaceChildren();
    if(close)return;
    button.setAttribute("aria-pressed","true");
    const title=node("h3",bin.label+" · "+eventSelect.selectedOptions[0].text,detail);
    title.tabIndex=-1;
    const list=node("ul","",detail);
    const next=node("button","Show more records",detail);next.type="button";
    let offset=0;
    function append(){
     for(const r of bin.projects.slice(offset,offset+10)){
      const li=node("li",r.town+" · ",list);
      node("a",r.name,li).href="#project="+r.id;
     }
     offset+=10;next.hidden=offset>=n;
    }
    next.onclick=append;append();title.focus();
   };
  }
 }
 if(summary){
  eventSelect.onchange=spanSelect.onchange=drawHistory;
  retry.onclick=()=>{failed=false;retry.hidden=true;loadHistory();};
 }
 function insights(){
  if(!byId("intel")?.open)return;
  const metrics=byId("metrics");
  metrics.replaceChildren();
  for(const [label,count] of [
   ["Total records",filtered.length],
   ["Business",filtered.filter(r=>r.group==="business").length],
   ["Housing",filtered.filter(r=>r.group==="homes").length],
   ["Other records",filtered.filter(r=>r.group!=="business"&&r.group!=="homes").length]
  ]){
   const card=node("div","",metrics);card.className="nn-metric";
   node("span",label,card);
   node("strong",count.toLocaleString(),card);
  }
  compare();drawHistory();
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
    const badge=byId("update-count");
    if(badge)badge.textContent="";
    clear.hidden=!old;
    save.disabled=!current.length;
    save.textContent=old?"Mark all current records as seen":"Start tracking";
    out.replaceChildren();
    if(!current.length){out.textContent="Follow towns with available records from Discover to get updates.";return;}
    if(!old){out.textContent="Ready to track "+current.length+" records.";return;}
    const changes=current.filter(r=>old.towns.includes(r.slug)&&normalizeStage(old.stages[r.id])!==r.stage);
    if(badge&&changes.length)badge.textContent=" · "+changes.length;
    node("p",changes.length+(changes.length===1?" update":" updates")+" since your last snapshot",out);
    if(current.some(r=>!old.towns.includes(r.slug)))node("p","Mark as seen to include newly followed towns.",out);
    const list=node("div","",out);
    let shown=0;
    const next=node("button","Show more updates",out);
    next.type="button";
    function append(){
     for(const r of changes.slice(shown,shown+20)){
     const line=node("p",r.town+" · "+(old.stages[r.id]||"New record")+" → "+r.stage+" · ",list);
     node("a",r.name,line).href="#project="+r.id;
     }
     shown+=20;
     next.hidden=shown>=changes.length;
    }
    next.onclick=append;
    append();
   }catch{out.textContent="Snapshot unavailable. Check device storage or clear the snapshot.";clear.hidden=false;}
  }
  save.onclick=()=>refresh("save");clear.onclick=()=>refresh("clear");refresh();
 }
 function showBusinesses(r,parent){
  if(!Array.isArray(r.businesses)||!r.businesses.length)return;
  const section=node("section","",parent);
  node("h3","Individual business statuses",section);
  for(const b of r.businesses){const line=node("p",b.name+" — "+b.label+" · "+b.location+" · Verified "+b.verified+" ",section);if(typeof b.source==="string"&&b.source.startsWith("https://"))node("a","Evidence source",line).href=b.source;}
  node("p","Reported project stage applies to the municipal application.",section);
 }
 function node(tag,value,parent){const n=document.createElement(tag);n.textContent=value;parent.append(n);return n;}
 function currentFilters(){
  return {query:q.value.trim(),category:cat.value,location:town.value,
   type:type?.value||"",stage:stage?.value||"",following:!!following?.checked,opening:!!opening?.checked};
 }
 function selectRecords(f,ignoreTown=false){
  const query=fold(f.query),terms=query.split(/\s+/).filter(Boolean),township=/ township$/.test(query);
  const followed=new Set(f.following&&window.NextNearbyTowns?NextNearbyTowns.read().map(t=>t.slug):[]);
  return rows.filter((r,i)=>(ignoreTown||!f.location||r.town===f.location)
   &&(!f.opening||!!r.opening_source)&&(!f.stage||r.stage===f.stage)&&(!f.following||followed.has(r.slug))
   &&(!f.category||r.group===f.category)&&(!f.type||(r.business_categories||[]).includes(f.type))
   &&(township ? (r.township||"").toLowerCase()+" township"===query
       : terms.every(t=>index[i].includes(t))));
 }
 function savedSearches(){
  const panel=byId("watches"),list=byId("watch-list"),note=byId("watch-note"),badge=byId("watch-count");
  if(!panel)return;
  const key="nextnearby-searches-v1";
  function read(){
   const all=JSON.parse(localStorage.getItem(key)||"[]");
   if(!Array.isArray(all)||all.length>10||all.some(w=>!w||typeof w.name!=="string"||
     !w.filters||typeof w.filters.query!=="string"||!w.seen||typeof w.seen!=="object"))throw Error();
   for(const w of all){w.filters.stage=normalizeStage(w.filters.stage);w.filters.opening=!!w.filters.opening;}
   return all;
  }
  function snapshot(matches){
   return Object.fromEntries(matches.filter(r=>r.id).map(r=>[r.id,r.stage]));
  }
  function apply(f){
   const controls=[[cat,f.category],[town,f.location],[type,f.type],[stage,f.stage]];
   if(controls.some(([control,value])=>value&&![...control.options].some(o=>o.value===value))){
    note.textContent="A saved filter is no longer available. Save a new search to replace it.";
    return;
   }
   q.value=f.query;following.checked=f.following;if(opening)opening.checked=!!f.opening;
   for(const [control,value] of controls)control.value=value;
   limit=40;show();
   count.tabIndex=-1;count.focus();count.scrollIntoView({block:"center"});
  }
  function update(edit){
   try{
    const all=read();
    if(edit){
     const message=edit(all);
     localStorage.setItem(key,JSON.stringify(all));
     note.textContent=message;
    }
    list.replaceChildren();
    let total=0;
    for(const watch of all){
     const matches=selectRecords(watch.filters);
     const changed=matches.filter(r=>r.id&&normalizeStage(watch.seen[r.id])!==r.stage);
     total+=changed.length;
     const card=node("article","",list);
     node("h3",watch.name,card);
     node("p",matches.length+" matching · "+changed.length+" new or updated",card);
     const buttons=node("div","",card);
     function button(label,fn){
      const b=node("button",label,buttons);b.type="button";b.onclick=fn;
     }
     function editOne(fn){
      update(items=>{
       const i=items.findIndex(w=>JSON.stringify(w.filters)===JSON.stringify(watch.filters));
       if(i<0)return "Search was removed in another tab.";
       return fn(items,i);
      });
     }
     button("View results",()=>apply(watch.filters));
     if(changed.length){
      const details=node("details","",card);
      node("summary","Review changes",details);
      const messages=node("div","",details);
      const moreUpdates=node("button","Show more changes",details);
      let offset=0;
      function append(){
       for(const r of changed.slice(offset,offset+20)){
        const before=watch.seen[r.id]||"New match";
        const line=node("p",r.town+" · "+before+" → "+r.stage+" · ",messages);
        node("a",r.name,line).href="#project="+r.id;
       }
       offset+=20;moreUpdates.hidden=offset>=changed.length;
      }
      moreUpdates.onclick=append;append();
      button("Mark seen",()=>editOne((items,i)=>{
       items[i].seen=snapshot(matches);return "Updates marked as seen.";
      }));
     }
     button("Remove",()=>editOne((items,i)=>{items.splice(i,1);return "Search removed.";}));
    }
    badge.textContent=total?" · "+total:"";
    if(!all.length)node("p","No saved searches yet.",list);
   }catch{
    note.textContent="Saved searches unavailable. Check browser storage or free up space.";
   }
  }
  byId("save-watch").onclick=()=>update(all=>{
   const f=currentFilters();
   if(!Object.values(f).some(Boolean))return "Choose a filter or enter a search first.";
   if(f.query.length>160)return "Use a search of 160 characters or fewer.";
   if(all.some(w=>JSON.stringify(w.filters)===JSON.stringify(f)))return "Already tracking this search.";
   if(all.length>=10)return "Remove a search before adding another.";
   const name=[f.query,f.location,f.type?type.selectedOptions[0].text:f.category?cat.selectedOptions[0].text:"",
    f.stage,f.following?"My towns":"",f.opening?"Opening reports":""].filter(Boolean).join(" · ");
   all.unshift({name,filters:f,seen:snapshot(selectRecords(f))});
   return "Search saved on this device.";
  });
  window.addEventListener("storage",e=>{if(e.key===key||e.key===null)update();});
  update();
 }
 function syncFavorites(){
  if(!window.NextNearbyFavorites)return;
  try{
   const ids=new Set(NextNearbyFavorites.read());
   for(const button of document.querySelectorAll("button[data-favorite]")){
    const active=ids.has(button.dataset.favorite);
    button.textContent=active?"♥ Saved":"♡ Save";
    button.setAttribute("aria-pressed",String(active));
   }
  }catch{}
 }
 window.addEventListener("storage",e=>{if(!e.key||e.key==="nextnearby-saved-v1")syncFavorites();});
 window.addEventListener("pageshow",e=>{if(e.persisted)syncFavorites();});
 function projectPanel(){
  const dialog=node("dialog","",document.body);
  dialog.id="project-panel";
  dialog.setAttribute("aria-labelledby","project-heading");
  const originalTitle=document.title;
  function dismiss(){
   if(history.state?.projectPanel)history.back();
   else{
    history.replaceState(history.state,"",location.pathname+location.search);
    render();
   }
  }
  dialog.oncancel=e=>{e.preventDefault();dismiss();};
  async function dates(r,section){
   try{
    const data=historyData||await fetch("milestones.json",{cache:"no-cache"}).then(res=>{
     if(!res.ok)throw Error();
     return res.json();
    });
    const values=data.months[r.id];
    if(!values)throw Error();
    section.replaceChildren();
    const labels={proposed:"Proposal",approved:"Approval",construction_start:"Construction start",completed:"Completion"};
    const entries=Object.entries(values).filter(([k])=>Object.hasOwn(labels,k)).sort((a,b)=>a[1].localeCompare(b[1]));
    if(!entries.length){section.textContent="No milestone dates reported.";return;}
    node("h3","Reported milestones",section);
    for(const [key,date] of entries){
     const line=node("div","",section);
     node("span",labels[key],line);
     node("strong",new Date(date+"-01T00:00:00Z").toLocaleDateString("en-US",{month:"short",year:"numeric",timeZone:"UTC"}),line);
    }
    node("p","Dates reflect municipal records. Completion alone does not establish an opening.",section);
   }catch{section.textContent="Milestone dates unavailable.";}
  }
  function render(){
   const match=/^#project=([a-f0-9]{32})$/.exec(location.hash);
   if(!match){
    if(dialog.open)dialog.close();
    document.title=originalTitle;
    return;
   }
   const r=rows.find(row=>row.id===match[1]);
   dialog.replaceChildren();
   const close=node("button","Close",dialog);
   close.onclick=dismiss;
   close.className="project-close";
   node("small","NextNearby · Municipal record",dialog);
   node("h2",r?.name||"Project unavailable",dialog).id="project-heading";
   if(!dialog.open)dialog.showModal();
   dialog.scrollTop=0;close.focus();
   if(!r){
    node("p","This project is no longer in the current index. Close to search for other records.",dialog);
    return;
   }
   document.title=r.name+" · "+r.town+" | NextNearby";
   node("p",[r.town,r.county,r.group,r.stage].filter(Boolean).join(" · "),dialog);
   if(r.description)node("p",r.description,dialog).setAttribute("data-nn-description","");
   if(r.opening)node("p",r.opening,dialog);
   showBusinesses(r,dialog);
   if(r.opening_source?.startsWith("https://"))node("a","Opening source",dialog).href=r.opening_source;
   const milestones=node("section","Loading milestones…",dialog);
   if(r.date_conflict){
    milestones.textContent="Timeline unavailable because source dates are out of sequence.";
    const labels=new Map([["proposed","Proposal"],["approved","Approval"],["construction_start","Construction start"],["completed","Completion"]]);
    for(const pair of Array.isArray(r.date_conflict_pairs)?r.date_conflict_pairs:[]){
     if(!labels.has(pair?.earlier_field)||!labels.has(pair?.later_field))continue;
     node("p",labels.get(pair.earlier_field)+" "+pair.earlier_date+" follows "+labels.get(pair.later_field)+" "+pair.later_date+".",milestones);
    }
   }
   else dates(r,milestones);
   if(r.date_context && r.action_source?.startsWith("https://cityofraleigh0drupal.blob.core.usgovcloudapi.net/")){
    node("p",r.date_context,dialog);
    node("a","City decision",dialog).href=r.action_source;
   }
   if(r.date_evidence?.startsWith("https://www.apexnc.org/"))node("a","Town submission report",dialog).href=r.date_evidence;
   if(r.record_source?.startsWith("https://"))node("a","Project source",dialog).href=r.record_source;
   if(/^[a-z0-9-]+$/.test(r.slug))node("a","View town records",dialog).href="../"+r.slug+"/";
   const actions=node("div","",dialog);actions.className="project-actions";
   const status=node("p","",dialog);status.setAttribute("role","status");
   if(window.NextNearbyFavorites){
    const save=node("button","",actions);
    save.dataset.favorite=r.id;
    function sync(){
     const active=NextNearbyFavorites.has(r.id);
     save.textContent=active?"♥ Saved":"♡ Save";
     save.setAttribute("aria-pressed",String(active));
     const other=out.querySelector('[data-project="'+r.id+'"] .save-project');
     if(other){other.textContent=save.textContent;other.setAttribute("aria-pressed",String(active));}
    }
    save.onclick=()=>{
     try{NextNearbyFavorites.toggle(r.id,r,save.getAttribute("aria-pressed")!=="true");sync();}
     catch{status.textContent="Unable to update saved projects on this device.";}
    };
    sync();
   }
   const url=location.origin+location.pathname+"#project="+r.id;
   const copy=node("button","Copy link",actions);
   copy.onclick=async()=>{
    try{await navigator.clipboard.writeText(url);status.textContent="Project link copied.";}
    catch{
     status.textContent="Select and copy this link.";
     const field=node("input","",status);field.value=url;field.readOnly=true;
     field.setAttribute("aria-label","Project link");field.select();
    }
   };
   if(navigator.share)node("button","Share",actions).onclick=async()=>{
    try{await navigator.share({title:r.name+" · "+r.town,url});}
    catch(e){if(e.name!=="AbortError")status.textContent="Use Copy link instead.";}
   };
  }
  document.addEventListener("click",e=>{
   const link=e.target.closest('a[href^="#project="]');
   if(!link||e.defaultPrevented||e.button||e.metaKey||e.ctrlKey||e.shiftKey||e.altKey)return;
   e.preventDefault();history.pushState({projectPanel:true},"",link.hash);render();
  });
  window.addEventListener("hashchange",render);
  window.addEventListener("popstate",()=>{if(dialog.open&&!location.hash.startsWith("#project="))render();});
  render();
 }
 let independent=[],independentState="idle",independentLimit=40;
 let independentFilterKey="";
 function loadIndependent(){
  if(independentState==="loading"||independentState==="ready")return;
  independentState="loading";
  fetch("../business-verification/registry.json").then(res=>{
   if(!res.ok)throw Error();
   return res.json();
  }).then(data=>{
   if(!Array.isArray(data.businesses))throw Error();
   const linked=new Set(rows.flatMap(r=>(r.businesses||[]).map(b=>b.id)));
   independent=data.businesses.filter(b=>!linked.has(b.id));
   independentState="ready";
   showIndependent(currentFilters());
  }).catch(()=>{
   independentState="failed";
   showIndependent(currentFilters());
  });
 }
 function showIndependent(f){
  const target=byId("independent-results");
  if(!target)return;
  target.replaceChildren();
  target.hidden=true;
  if((f.category&&f.category!=="business")||f.opening||f.stage||f.type)return;
  const terms=fold(f.query).split(/\s+/).filter(Boolean);
  if(!terms.length&&!f.location&&f.category!=="business")return;
  if(independentState!=="ready"){
   target.hidden=false;
   if(independentState==="failed"){
    node("a","Browse business listings separately",target).href="../business-verification/";
    const retry=node("button","Retry business listings",target);retry.type="button";
    retry.addEventListener("click",()=>{independentState="idle";showIndependent(currentFilters())});
   }else{
    node("p","Loading independent business listings…",target);
    loadIndependent();
   }
   return;
  }
  const towns=new Set((window.NextNearbyTowns?.read()||[]).map(t=>t.name));
  const filterKey=JSON.stringify(f);
  if(filterKey!==independentFilterKey){independentLimit=40;independentFilterKey=filterKey;}
  const found=independent.filter(b=>(!f.location||b.town===f.location)&&(!f.following||towns.has(b.town))&&
   terms.every(t=>fold([b.name,b.town,b.location,b.center].join(" ")).includes(t)));
  if(!found.length)return;
  target.hidden=false;
  node("h2","Independent business listings ("+found.length+")",target);
  node("p","These listings are separate from municipal project totals.",target);
  const grid=node("div","",target);grid.className="grid";
  for(const b of found.slice(0,independentLimit)){
   const card=node("article","",grid);
   node("a",b.name,card).href="../business-verification/#"+encodeURIComponent(b.id);
   node("p",b.town+" · "+b.location,card);
   node("p",b.label+" · Checked "+b.verified,card);
   if(typeof b.source==="string"&&b.source.startsWith("https://"))node("a","Source",card).href=b.source;
  }
  if(found.length>independentLimit){
   const moreIndependent=node("button","Show more business listings ("+Math.min(40,found.length-independentLimit)+")",target);
   moreIndependent.type="button";
   moreIndependent.onclick=()=>{independentLimit+=40;showIndependent(currentFilters());};
  }
 }
 const wilson=byId('wilson-results');
 const wilsonIndex=JSON.parse(byId('wilson-lookup')?.textContent||'[]').map(t=>fold('Wilson County Condado de Wilson '+t));
 if(wilson)wilson.querySelector('a').addEventListener('click',()=>{
  try{sessionStorage.setItem('nn-wilson-query',q.value.trim())}catch{}
 });
 function show(){
  const filters=currentFilters();
  if(wilson){
   const terms=fold(filters.query).split(/\s+/).filter(Boolean);
   wilson.hidden=!terms.length||!!(filters.location||filters.opening||filters.following||filters.type||filters.stage||filters.category)
    ||!wilsonIndex.some(line=>terms.every(t=>line.includes(t)));
  }
  showIndependent(filters);
  if(opening)byId("opening-note").hidden=!opening.checked;
  cohort=selectRecords(filters,true);
  const matches=town.value?cohort.filter(r=>r.town===town.value):cohort;
  filtered=matches;insights();
  const cards=document.createDocumentFragment();
  let savedIds=new Set();
  try{if(window.NextNearbyFavorites)savedIds=new Set(NextNearbyFavorites.read());}catch{}
  for(const r of matches.slice(0,limit)){
   const card=document.createElement("article");cards.append(card);
   card.dataset.project=r.id;
   card.className="nn-development-card";
   const stageKey=String(r.stage||"").toLowerCase();
   card.dataset.stage=["approved","completed","under construction","proposed","under review"].includes(stageKey)?stageKey.replaceAll(" ","-"):"unknown";
   const kind=node("p",({homes:"Housing",business:"Commercial",other:"Other development"})[r.group]||"Development",card);kind.className="nn-development-kind";
   node("a",r.name,node("h2","",card)).href="#project="+r.id;
   node("p",r.town,card).className="nn-development-town";
   node("p",r.stage||"Status unknown",card).className="nn-development-status";
   if(type&&r.business_categories?.length){const labels=r.business_categories.map(k=>categoryLabels.get(k)||k);node("p","Project type: "+labels.join(", "),card);}
   if(r.date_conflict)node("p","Milestone dates conflict in the source record; timeline unconfirmed.",card);
   if(r.opening)node("p",r.opening,card);
   showBusinesses(r,card);
   if(typeof r.opening_source==="string"&&/^https:\/\//i.test(r.opening_source))node("a","Opening source",card).href=r.opening_source;
   if(r.description){const details=node("details","",card);details.className="nn-development-evidence";node("summary","Project description",details);node("p",r.description,details).setAttribute("data-nn-description","");}
   if(r.id&&window.NextNearbyFavorites){const save=node("button","",card);save.type="button";save.className="save-project";save.dataset.favorite=r.id;const sync=(active=NextNearbyFavorites.has(r.id))=>{save.textContent=active?"♥ Saved":"♡ Save";save.setAttribute("aria-pressed",String(active));};sync(savedIds.has(r.id));save.addEventListener("click",()=>{try{NextNearbyFavorites.toggle(r.id,r,save.getAttribute("aria-pressed")!=="true");sync();const feedback=document.getElementById("save-feedback");if(feedback)feedback.textContent=NextNearbyFavorites.has(r.id)?"Saved. Tracking changes on this device.":"Development removed from Saved.";}catch(e){const feedback=document.getElementById("save-feedback");if(feedback)feedback.textContent="Unable to save on this device. Check browser storage settings.";}});}
   const a=node("a","View town records",card);a.className="nn-development-cta";
   if(/^[a-z0-9-]+$/.test(r.slug))a.href="../"+r.slug+"/";
  }
  out.replaceChildren(cards);
  const advancedCount=[type?.value,stage?.value,opening?.checked,following?.checked].filter(Boolean).length;
  byId("active-filter-count").textContent=advancedCount?"("+advancedCount+" active)":"";
  const mapParams=new URLSearchParams();
  if(q.value.trim())mapParams.set("q",q.value.trim());
  if(cat.value)mapParams.set("category",cat.value);
  if(town.value)mapParams.set("town",town.value);
  if(stage?.value)mapParams.set("stage",stage.value);
  if(following?.checked)mapParams.set("following","1");
  if(opening?.checked)mapParams.set("openings","1");
  byId("search-map-link").href="../map/"+(mapParams.size?"?"+mapParams:"");
  count.textContent=matches.length+" matching records · showing "+Math.min(limit,matches.length);
  more.hidden=limit>=matches.length;
 }
 try{
  const feed=document.documentElement.dataset.searchFeed;
  let packed;
  if(feed&&window.DecompressionStream){
   try{
    const response=await fetch(feed,{cache:'no-cache'});
    if(response.ok)packed=await new Response(response.body.pipeThrough(new DecompressionStream('gzip'))).json();
   }catch{ /* Use the standard index below. */ }
  }
  if(Array.isArray(packed)&&packed.length)rows=packed;
  else{
   const res=await fetch("projects.json");if(!res.ok)throw Error("Unavailable");
   rows=await res.json();
  }
  for(const row of rows)row.stage=normalizeStage(row.stage);
  index=rows.map(r=>fold([keywords[r.group],...(r.business_categories||[]).map(k=>keywords[k]),window.nnStageLabels?.[r.stage],r.name,r.description,r.town,r.county,r.stage,r.township?r.township+" Township":"",...(r.businesses||[]).flatMap(b=>[b.name,b.location,b.center,b.site])].join(" ")));
  byId("intel")?.addEventListener("toggle",insights);
  updates();
  for(const name of [...new Set(rows.map(r=>r.town))].sort()){const o=node("option",name,town);o.value=name;}
  const params=new URLSearchParams(location.search);q.value=params.get("q")||"";const initial=params.get("category");if(["business","homes","other"].includes(initial))cat.value=initial;const place=params.get("town");if([...town.options].some(o=>o.value===place))town.value=place;
  if(stage){
   for(const value of [...new Set(rows.map(r=>r.stage))].sort())node("option",value,stage).value=value;
   stage.value=normalizeStage(params.get("stage")||"");
   if(stage.selectedIndex<0)stage.selectedIndex=0;
   stage.onchange=()=>{limit=40;show();};
  }
  if(left&&right){
   for(const control of [left,right]){
    for(const option of [...town.options].slice(1))control.append(option.cloneNode(true));
    control.onchange=compare;
   }
   if(town.value)left.value=town.value;
   right.selectedIndex=left.selectedIndex===0?1:0;
  }
  byId("reset-filters")?.addEventListener("click",()=>{
   for(const control of [q,cat,town,type,stage])if(control)control.value="";
   if(following)following.checked=false;
   if(opening)opening.checked=false;
   limit=40;show();
  });
  if(type){const initialType=params.get("type");if([...type.options].some(o=>o.value===initialType)){type.value=initialType;if(initialType)cat.value="business";}type.addEventListener("change",()=>{if(type.value)cat.value="business";limit=40;show();});}
  // Keep search and comparison results synchronous; normalize the query once per filter pass.
  q.addEventListener("input",()=>{limit=40;show();});
  q.addEventListener("change",()=>{limit=40;show();});
  for(const control of [cat,town])control.addEventListener("change",()=>{if(control===cat&&type&&cat.value!=="business")type.value="";limit=40;show();});
  if(opening){opening.checked=params.get("openings")==="1";opening.onchange=()=>{limit=40;show();};}
  if(following){following.checked=params.get("following")==="1";following.addEventListener("change",()=>{limit=40;show();});}
  more.addEventListener("click",()=>{limit+=40;show();});
  show();
  savedSearches();
  const advanced=byId("advanced-filters"), compact=matchMedia("(max-width:699px)");
  function syncAdvanced(){advanced.open=!compact.matches;}
  syncAdvanced();compact.addEventListener("change",syncAdvanced);
  if(location.hash==="#intel"){byId("intel").open=true;byId("intel").scrollIntoView();}
  projectPanel();
  if(location.hash==="#town-updates"&&byId("town-updates")){byId("town-updates").open=true;byId("town-updates").scrollIntoView();}
  if(location.hash==="#watches"&&byId("watches")){byId("watches").open=true;byId("watches").scrollIntoView();}
 }catch(e){count.textContent="Search records could not load. Please use the town directory or try again.";}
})();
