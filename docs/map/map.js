"use strict";
(async()=>{
 const el=id=>document.getElementById(id);
 const town=el("map-town"), category=el("map-category"), stage=el("map-stage"), query=el("map-query"), list=el("map-list"), count=el("map-count"), more=el("map-more");
 const saved=el("map-saved"),followed=el("map-followed"),reports=el("map-reports");
 const feedback=el("map-feedback");
 let savedIds=new Set(),timer;
 function actions(parent,r){
  if(r.directory_only||!/^[a-f0-9]{32}$/.test(r.id))return;
  const tools=add(parent,"div","");tools.className="map-actions";
  add(tools,"a","Project details").href="../search/#project="+r.id;
  if(!window.NextNearbyFavorites)return;
  const b=add(tools,"button","");b.type="button";b.dataset.saveId=r.id;
  function sync(button){
   const active=savedIds.has(r.id);
   button.textContent=active?"♥ Saved":"♡ Save";
   button.setAttribute("aria-pressed",String(active));
  }
  sync(b);
  b.onclick=()=>{
   try{
    const active=NextNearbyFavorites.toggle(r.id,r,b.getAttribute("aria-pressed")!=="true");
    if(active)savedIds.add(r.id);else savedIds.delete(r.id);
    document.querySelectorAll('[data-save-id="'+r.id+'"]').forEach(sync);
    feedback.textContent=r.name+(active?" saved.":" removed from Saved.");
    if(saved?.checked)filter();
   }catch{feedback.textContent="Unable to update saved projects. Check browser storage.";}
  };
 }
 const colors={business:"#087d65",homes:"#245ba2",other:"#8054aa"};
 let places={};
 let map=null, layer=null, rows=[], matching=[], markers=[], limit=40, omitted=0;
 const {fold,keywords}=window.nnSearchTerms||{fold:value=>value.toLowerCase(),keywords:{}};
 const searchText=new WeakMap(),markerCache=new WeakMap();
 function add(parent,tag,value){const n=document.createElement(tag);n.textContent=value;parent.append(n);return n;}
 function link(parent,r){
  if(r.record_source?.startsWith("https://")){
   add(parent,"a","Project source").href=r.record_source;
   add(parent,"br","");
  }
  if(typeof r.opening_source==="string"&&r.opening_source.startsWith("https://")){
   add(parent,"p",r.opening);
   add(parent,"a","Opening source").href=r.opening_source;
   add(parent,"br","");
  }if(/^[a-z0-9-]+$/.test(r.slug)){const a=add(parent,"a","View town records");a.href="../"+r.slug+"/";}}
 function businessLinks(parent,r){
  if(!r.businesses?.length)return;
  const box=add(parent,"div","");
  box.style.cssText="max-height:135px;overflow:auto;overflow-wrap:anywhere;margin:6px 0";
  add(box,"small",r.businesses.length===1&&r.businesses[0].coordinates&&!r.businesses[0].site?"Approximate business address":"Project location · individual units may vary");
  for(const b of r.businesses){
   const line=add(box,"div","");
   add(line,"a",b.name).href="../business-verification/#"+encodeURIComponent(b.id);
   add(line,"span"," · "+b.label);
  }
 }
 function detail(r){const d=document.createElement("div");add(d,"strong",r.name);add(d,"p",r.town+(r.township?" · "+r.township+" Township":"")+" · "+r.stage);if(r.date_conflict)add(d,"p","Milestone dates conflict in the source record; timeline unconfirmed.");if(r.opening&&!r.opening_source)add(d,"p",r.opening);businessLinks(d,r);link(d,r);actions(d,r);return d;}
 function fit(){if(map)map.invalidateSize({pan:false});if(map&&markers.length){const b=L.latLngBounds(markers.map(m=>m.getLatLng()));map.fitBounds(b,{padding:[25,25],maxZoom:15});}}
 function showList(){
   list.replaceChildren();
   matching.slice(0,limit).forEach((r,i)=>{const row=add(list,"div","");const b=add(row,"button",r.name+" — "+r.town+" · "+r.stage);b.type="button";
    if(map)b.addEventListener("click",()=>{map.setView(markers[i].getLatLng(),Math.max(map.getZoom(),14));markers[i].openPopup();});
    else {b.disabled=true;link(row,r);}
    businessLinks(row,r);actions(row,r);
   });
   more.hidden=limit>=matching.length;
 }
 function filter(){
   const terms=fold(query.value.trim()).split(/\s+/).filter(Boolean);
   clearTimeout(timer);
   try{savedIds=new Set(window.NextNearbyFavorites?.read()||[]);}
   catch{savedIds=new Set();feedback.textContent="Saved items unavailable on this device.";}
   const slugs=new Set((window.NextNearbyTowns?.read()||[]).map(t=>t.slug));
   matching=rows.filter(r=>(!saved?.checked||savedIds.has(r.id))&&(!followed?.checked||slugs.has(r.slug))&&(!reports?.checked||r.opening_source)&&(!town.value||r.town===town.value)&&(!category.value||r.group===category.value)&&(!stage.value||r.stage===stage.value)&&terms.every(t=>searchText.get(r).includes(t)));
   if(layer)layer.clearLayers();markers=[];
   if(map){for(const r of matching){let m=markerCache.get(r);if(!m){m=L.circleMarker(r.coordinates,{radius:6,color:colors[r.group]||"#555",weight:2,fillOpacity:.75}).bindPopup(()=>detail(r));markerCache.set(r,m);}m.addTo(layer);markers.push(m);}}
   const standalone=matching.filter(r=>r.directory_only).length;
   const place=places[town.value];
   const missing=place?place.unmapped:omitted;
   count.textContent=(matching.length-standalone)+" mapped projects · "+standalone+" additional business locations"+(map?"":" · Map unavailable; list remains available.");
   if(missing){
    add(count,"span"," · "+missing+(missing===1?" project lacks":" projects lack")+" coordinates "+(place?"in "+town.value:"across all locations")+". ");
    if(place&&/^[a-z0-9-]+$/.test(place.slug))add(count,"a","View "+town.value+" records").href="../"+place.slug+"/";
   }
   const noPins=place&&!rows.some(r=>r.town===town.value);
   el("development-map").hidden=!map||!!noPins;
   el("map-fit").hidden=!map||!!noPins;
   limit=40;showList();fit();
   list.scrollTop=0;
   if(!matching.length)add(list,"p",noPins?"No verified map positions yet. Use the town page for local records.":"No matching locations. Clear filters or try another town.");
 }
 try{
   const res=await fetch("projects.json");if(!res.ok)throw Error("Map data unavailable");const data=await res.json();places=data.places||{};rows=[...data.records,...(data.business_locations||[])];for(const r of rows){
    const businesses=r.businesses||[];
    const categories=[...(r.business_categories||[]),...businesses.flatMap(b=>data.listing_categories?.[b.id]||[])];
    searchText.set(r,fold([r.name,r.town,r.township?r.township+" Township":"",r.stage,window.nnStageLabels?.[r.stage],
      keywords[r.group],...categories.map(k=>keywords[k]),...businesses.flatMap(b=>[b.name,b.location,b.center,b.site])].join(" ")));
   }omitted=data.missing_or_invalid_coordinates;
   for(const r of rows)if(r.stage==="propsoed")r.stage="proposed";
   if(typeof L!=="undefined"){map=L.map("development-map",{preferCanvas:true}).setView([35.78,-78.8],9);L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png",{maxZoom:19,attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'}).addTo(map);layer=L.layerGroup().addTo(map);const pane=map.getPane("tilePane");if(getComputedStyle(pane).position!=="absolute"){map.remove();map=null;layer=null;}else if(typeof ResizeObserver!=="undefined"){new ResizeObserver(()=>map?.invalidateSize({pan:false})).observe(el("development-map"));}}
   for(const [select,key] of [[town,"town"],[stage,"stage"]])for(const value of [...new Set([...rows.map(r=>r[key]),...(key==="town"?Object.keys(places):[])])].sort()){const o=add(select,"option",value);o.value=value;}
   if(!map){el("development-map").hidden=true;el("map-fit").hidden=true;}
   const params=new URLSearchParams(location.search);
   query.value=params.get("q")||"";
   for(const control of [town,category,stage]){
    const value=params.get(control.id.slice(4));
    if([...control.options].some(o=>o.value===value))control.value=value;
   }
   for(const c of [town,category,stage,saved,followed,reports])if(c)c.addEventListener("change",filter);
   if(saved)saved.checked=params.get("saved")==="1";
   if(followed)followed.checked=params.get("following")==="1";
   if(reports)reports.checked=params.get("openings")==="1";
   query.oninput=()=>{clearTimeout(timer);timer=setTimeout(filter,150);};
   el("map-reset")?.addEventListener("click",()=>{
    for(const c of [query,town,category,stage])c.value="";
    for(const c of [saved,followed,reports])c.checked=false;
    feedback.textContent="";filter();
   });
   window.addEventListener("storage",e=>{if(!e.key||e.key.startsWith("nextnearby-"))filter();});
   window.addEventListener("pageshow",e=>{if(e.persisted)filter();});
   el("map-fit").addEventListener("click",fit);more.addEventListener("click",()=>{limit+=40;showList();});filter();if(map)document.dispatchEvent(new CustomEvent("nextnearby-map-ready",{detail:{map}}));
 }catch(e){count.textContent="Development map data could not load. Please use universal search.";}
})();

;(()=>{
 const compact=matchMedia("(max-width:699px)");
 const advanced=document.getElementById("map-extra-filters");
 const transport=document.getElementById("map-transport-disclosure");
 const link=document.getElementById("map-search-link");
 if(!advanced||!transport||!link)return;
 function layout(){advanced.open=!compact.matches;transport.open=!compact.matches;}
 layout();compact.addEventListener("change",layout);
 function sync(){
  const p=new URLSearchParams();
  for(const [id,key] of [["map-query","q"],["map-town","town"],["map-category","category"],["map-stage","stage"]]){
   const value=document.getElementById(id)?.value;
   if(value)p.set(key,value);
  }
  if(document.getElementById("map-followed")?.checked)p.set("following","1");
  if(document.getElementById("map-reports")?.checked)p.set("openings","1");
  link.href="../search/"+(p.toString()?"?"+p.toString():"");
 }
 link.addEventListener("click",sync);
})();
