"use strict";
(async()=>{
 const el=id=>document.getElementById(id);
 const town=el("map-town"), category=el("map-category"), stage=el("map-stage"), query=el("map-query"), list=el("map-list"), count=el("map-count"), more=el("map-more");
 const colors={business:"#087d65",homes:"#245ba2",other:"#8054aa"};
 let map=null, layer=null, rows=[], matching=[], markers=[], limit=40, omitted=0;
 function add(parent,tag,value){const n=document.createElement(tag);n.textContent=value;parent.append(n);return n;}
 function link(parent,r){
  if(typeof r.opening_source==="string"&&r.opening_source.startsWith("https://")){
   add(parent,"p",r.opening);
   add(parent,"a","Opening source").href=r.opening_source;
   add(parent,"br","");
  }if(/^[a-z0-9-]+$/.test(r.slug)){const a=add(parent,"a","View town records");a.href="../"+r.slug+"/";}}
 function detail(r){const d=document.createElement("div");add(d,"strong",r.name);add(d,"p",r.town+" · "+r.stage);if(r.opening&&!r.opening_source)add(d,"p",r.opening);link(d,r);return d;}
 function fit(){if(map&&markers.length){const b=L.latLngBounds(markers.map(m=>m.getLatLng()));map.fitBounds(b,{padding:[25,25],maxZoom:15});}}
 function showList(){
   list.replaceChildren();
   matching.slice(0,limit).forEach((r,i)=>{const row=add(list,"div","");const b=add(row,"button",r.name+" — "+r.town+" · "+r.stage);b.type="button";
    if(map)b.addEventListener("click",()=>{map.setView(markers[i].getLatLng(),Math.max(map.getZoom(),14));markers[i].openPopup();});
    else {b.disabled=true;link(row,r);}
   });
   more.hidden=limit>=matching.length;
 }
 function filter(){
   const terms=query.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
   matching=rows.filter(r=>(!town.value||r.town===town.value)&&(!category.value||r.group===category.value)&&(!stage.value||r.stage===stage.value)&&terms.every(t=>(r.name+" "+r.town).toLowerCase().includes(t)));
   if(layer)layer.clearLayers();markers=[];
   if(map){for(const r of matching){const m=L.circleMarker(r.coordinates,{radius:6,color:colors[r.group]||"#555",weight:2,fillOpacity:.75}).bindPopup(detail(r));m.addTo(layer);markers.push(m);}}
   count.textContent=matching.length+" mapped records match · "+omitted+" records lack usable coordinates"+(map?"":" · Map unavailable; list remains available.");
   limit=40;showList();fit();
 }
 try{
   const res=await fetch("projects.json");if(!res.ok)throw Error("Map data unavailable");const data=await res.json();rows=data.records;omitted=data.missing_or_invalid_coordinates;
   if(typeof L!=="undefined"){map=L.map("development-map",{preferCanvas:true}).setView([35.78,-78.8],9);L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png",{maxZoom:19,attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'}).addTo(map);layer=L.layerGroup().addTo(map);}
   for(const [select,key] of [[town,"town"],[stage,"stage"]])for(const value of [...new Set(rows.map(r=>r[key]))].sort()){const o=add(select,"option",value);o.value=value;}
   for(const c of [town,category,stage,query])c.addEventListener(c===query?"input":"change",filter);
   el("map-fit").addEventListener("click",fit);more.addEventListener("click",()=>{limit+=40;showList();});filter();
 }catch(e){count.textContent="Development map data could not load. Please use universal search.";}
})();
