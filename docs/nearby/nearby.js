"use strict";
(()=>{
 const $=id=>document.getElementById(id);
 const place=$("place"),status=$("status"),list=$("list"),radius=$("radius"),kind=$("kind");
 $("locate").disabled=true;
 const categories=new Map();
 let fixes=null,records=null,version=0,limit=12;
 function miles([a,b],[x,y]){
  const rad=Math.PI/180;
  const h=Math.sin((a-x)*rad/2)**2+Math.cos(a*rad)*Math.cos(x*rad)*Math.sin((b-y)*rad/2)**2;
  return 7917.6*Math.asin(Math.min(1,Math.sqrt(h)));
 }
 function add(parent,tag,text){const n=document.createElement(tag);n.textContent=text;parent.append(n);return n}
 function draw(){
  list.replaceChildren();$("more").hidden=true;radius.disabled=!fixes;
  if(!records)return;
  if(!fixes&&!place.value){status.textContent="Use your location or choose a town to start.";return}
  const rows=[];
  for(const item of records){
   if(kind.value.startsWith("type:")){
    if(item.group!=="business"||!item.business_categories?.includes(kind.value.slice(5)))continue;
   }else if(kind.value&&item.group!==kind.value)continue;
   if(!fixes&&item.slug!==place.value)continue;
   const distance=fixes?miles(fixes.coords,item.coordinates):null;
   if(fixes&&distance>parseInt(radius.value,10))continue;
   rows.push({item,distance});
  }
  rows.sort((a,b)=>a.distance-b.distance||a.item.name.localeCompare(b.item.name));
  status.textContent=(rows.length?rows.length+" matching "+(rows.length===1?"record":"records"):"No matching mapped records")+
   (fixes?" within "+radius.value+" · location accuracy about "+Math.ceil(fixes.accuracy)+" m":" in "+place.selectedOptions[0].textContent)+
   (!rows.length?" · Try another filter or area.":"");
  for(const {item,distance} of rows.slice(0,limit)){
   const card=add(list,"article","");
   add(card,"strong",(distance===null?"":(distance<0.1?"<0.1":distance.toFixed(1))+" mi · ")+item.town);
   add(card,"h2",item.name);
   const labels=(item.business_categories||[]).filter(k=>k!=="unclassified").map(k=>categories.get(k)).filter(Boolean);
   add(card,"p",[item.stage,...labels].join(" · "));
   if(item.case_number)add(card,"p","Case "+item.case_number);
   add(card,"a",item.listing?"View business →":"View project →").href=item.listing?"../businesses/"+item.id+"/":"../search/#project="+item.id;
  }
  $("more").hidden=limit>=rows.length;
 }
 function clear(){
  version++;fixes=null;limit=12;$("clear").hidden=true;$("locate").disabled=!records;draw();
 }
 $("clear").onclick=clear;place.onchange=clear;
 kind.onchange=radius.onchange=()=>{limit=12;draw()};
 $("more").onclick=()=>{limit+=12;draw()};
 $("locate").onclick=()=>{
  place.value="";clear();
  if(!navigator.geolocation){status.textContent="Location unavailable. Choose a town instead.";return}
  const ticket=version;
  $("locate").disabled=true;$("clear").hidden=false;status.textContent="Finding your location…";
  function fail(){if(ticket!==version)return;clear();status.textContent="Location unavailable. Choose a town or retry with location access enabled."}
  try{navigator.geolocation.getCurrentPosition(({coords})=>{
   if(ticket!==version)return;
   fixes={coords:[coords.latitude,coords.longitude],accuracy:coords.accuracy};
   $("locate").disabled=false;draw();
  },fail,{timeout:15000,maximumAge:0,enableHighAccuracy:false})}catch{fail()}
 };
 window.addEventListener("pagehide",clear);
 fetch("../map/projects.json",{credentials:"omit"}).then(r=>{if(!r.ok)throw Error();return r.json()}).then(data=>{
  for(const [key,label] of Object.entries(data.categories||{})){
   if(/^[a-z]+$/.test(key)&&typeof label==="string")categories.set(key,label);
  }
  if(categories.size){
   const group=document.createElement("optgroup");
   group.label="Business categories";
   for(const [key,label] of categories)group.append(new Option(label,"type:"+key));
   kind.append(group);
  }
  records=data.records.filter(x=>!x.businesses?.length&&/^[a-f0-9]{32}$/.test(x.id)&&Array.isArray(x.coordinates)&&x.coordinates.length===2&&x.coordinates.every(Number.isFinite)&&
   /^(proposed|under review|approved|under construction|zoning approved|permit approved|permit reported|construction reported|future proposal|contracts awarded|approved · no contracts reported|new proposal|site plan approved|funding approved|work reported)$/i.test(x.stage));
  const stages={coming_soon:"Coming soon",announced:"Announced",proposed:"Proposed",under_review:"Under review",approved:"Approved"};
  const seen=new Set();
  for(const site of [...data.records,...(data.business_locations||[])])for(const b of site.businesses||[]){
   if(!Object.hasOwn(stages,b.status)||seen.has(b.id)||!/^[a-z0-9-]+$/.test(b.id))continue;
   const coordinates=b.coordinates||site.coordinates;
   if(!Array.isArray(coordinates)||coordinates.length!==2||!coordinates.every(Number.isFinite))continue;
   seen.add(b.id);
   records.push({listing:true,id:b.id,name:b.name,town:b.town||site.town,slug:site.slug,group:"business",business_categories:data.listing_categories?.[b.id],stage:stages[b.status],coordinates});
  }
  const places=new Map(data.records.map(x=>[x.slug,x.town]));
  for(const [id,name] of [...places].sort((a,b)=>a[1].localeCompare(b[1])))place.add(new Option(name,id));
  $("locate").disabled=false;
  draw();
 }).catch(()=>{clear();$("locate").disabled=true;status.textContent="Records unavailable. Reload this page or try the full map."});
})();