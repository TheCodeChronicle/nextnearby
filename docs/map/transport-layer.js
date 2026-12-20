"use strict";
(()=>{
 const el=id=>document.getElementById(id);
 const enable=el("transport-map-enable"),county=el("transport-map-county"),year=el("transport-map-year"),status=el("transport-map-status"),fit=el("transport-map-fit");
 if(!enable)return;
 let map,layer,records,features,loading=false;
 const add=(parent,tag,value)=>{const node=document.createElement(tag);node.textContent=value;parent.append(node);return node;};
 const options=(select,values)=>{for(const value of [...new Set(values)].filter(Boolean).sort()){const o=add(select,"option",value);o.value=value;}};
 function details(feature){
  const r=records.get(feature.properties.tip),d=document.createElement("div");
  add(d,"strong",r.tip+" · "+(r.routes.join(" / ")||"Transportation project"));
  add(d,"p",r.descriptions.join(" / ")||"Description not supplied");
  add(d,"p","County: "+r.counties.join(", "));
  add(d,"p","Scheduled construction: "+(r.years.join(" / ")||"Not supplied"));
  add(d,"p","Program listing; actual construction status unverified.");
  add(d,"a","Official NCDOT program").href="https://www.ncdot.gov/initiatives-policies/Transportation/stip/Pages/default.aspx";
  return d;
 }
 function draw(){
  if(layer){map.removeLayer(layer);layer=null;}
  fit.disabled=true;
  if(!enable.checked){status.textContent="Transportation layer hidden.";return;}
  if(!map||!records||!features)return;
  const selected=features.filter(f=>{const r=records.get(f.properties.tip);return r&&(!county.value||r.counties.includes(county.value))&&(!year.value||r.years.includes(year.value));});
  layer=L.geoJSON(selected,{style:{color:"#b46b12",weight:3,opacity:.85},pointToLayer:(_,p)=>L.circleMarker(p,{radius:5,color:"#b46b12",fillOpacity:.8}),onEachFeature:(f,l)=>l.bindPopup(()=>details(f))}).addTo(map);
  const unique=new Set(selected.map(f=>f.properties.tip)).size;
  status.textContent=unique.toLocaleString()+" mapped transportation program IDs · "+selected.length.toLocaleString()+" geographic features";
  fit.disabled=!layer.getBounds().isValid();
 }
 async function load(){
  if(!enable.checked){if(map)draw();return;}
  if(!map){status.textContent="Interactive map unavailable; browse the transportation directory.";return;}
  if(records){draw();return;}
  if(loading)return;
  loading=true;status.textContent="Loading official transportation geography…";
  try{
   const [data,geo]=await Promise.all(["/transportation-data.json","/transportation-geometry.json"].map(async url=>{const r=await fetch(url,{credentials:"same-origin"});if(!r.ok)throw Error("Unavailable");return r.json();}));
   if(data.schema_version!==1||geo.type!=="FeatureCollection"||data.checked_at!==geo.checked_at||!Array.isArray(data.projects)||!Array.isArray(geo.features))throw Error("Snapshot mismatch");
   const lookup=new Map(data.projects.map(r=>[r.tip,r]));
   if(lookup.size!==data.projects.length||lookup.size!==geo.project_count||geo.features.some(f=>!lookup.has(f.properties?.tip)||!["MultiPoint","MultiLineString"].includes(f.geometry?.type)))throw Error("Invalid geography");
   records=lookup;features=geo.features;
   options(county,data.projects.flatMap(r=>r.counties));options(year,data.projects.flatMap(r=>r.years));draw();
  }catch{status.textContent="Validated transportation geography is unavailable. Existing development locations are unaffected.";}
  finally{loading=false;}
 }
 document.addEventListener("nextnearby-map-ready",e=>{map=e.detail.map;if(enable.checked)load();},{once:true});
 enable.addEventListener("change",load);county.addEventListener("change",draw);year.addEventListener("change",draw);
 fit.addEventListener("click",()=>{if(layer?.getBounds().isValid()){map.getContainer().hidden=false;map.invalidateSize({pan:false});map.fitBounds(layer.getBounds(),{padding:[25,25],maxZoom:15});}});
})();
