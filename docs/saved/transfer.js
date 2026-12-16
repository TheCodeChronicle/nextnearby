"use strict";
(()=>{
 const el=id=>document.getElementById(id);
 const note=el("transfer-status"),merge=el("merge-list"),file=el("backup-file");
 if(!note)return;
 const keys=["nextnearby-saved-v1","nextnearby-followed-towns-v1","nextnearby-searches-v1"];
 const limit=8*1024*1024;
 let pending=null;
 function check(ok){if(!ok)throw Error("Invalid backup");}
 function string(s,max){check(typeof s==="string"&&s.length<=max);return s;}
 function id(x){check(typeof x==="string"&&/^[a-f0-9]{32}$/.test(x));return x;}
 function town(t){
  check(/^[a-z0-9-]{1,100}$/.test(string(t.slug,100))&&string(t.name,150).trim());
  return {slug:t.slug,name:t.name};
 }
 function alertItem(w){
  const f=w.filters;
  check(typeof f.following==="boolean"&&(!("opening" in f)||typeof f.opening==="boolean"));
  const filters={query:string(f.query,160),category:string(f.category,40),location:string(f.location,150),
   type:string(f.type,100),stage:string(f.stage,150),following:f.following,opening:!!f.opening};
  check(w.seen&&typeof w.seen==="object"&&!Array.isArray(w.seen));
  const seen=Object.fromEntries(Object.entries(w.seen).map(([k,v])=>[id(k),string(v,150)]));
  return {name:string(w.name,800),filters,seen};
 }
 function clean(groups){
  check(Array.isArray(groups)&&groups.length===3&&groups.every(Array.isArray));
  return groups.map((items,i)=>items.map([id,town,alertItem][i]));
 }
 function read(){return keys.map(k=>localStorage.getItem(k));}
 function local(raw){return clean(raw.map(s=>s===null?[]:JSON.parse(s)));}
 function combine(raw,incoming){
  return local(raw).map((items,i)=>{
   const unique=new Map();
   for(const x of [...items,...incoming[i]]){
    const k=i===0?x:i===1?x.slug:JSON.stringify(x.filters);
    if(!unique.has(k))unique.set(k,x);
   }
   if(unique.size>[5000,5000,10][i])throw Error("Limit");
   return [...unique.values()];
  });
 }
 el("export-list").onclick=()=>{
  try{
   const data=local(read());
   const blob=new Blob([JSON.stringify({format:"nextnearby-v1",data})],{type:"application/json"});
   check(blob.size<=limit);
   const a=document.createElement("a");
   a.href=URL.createObjectURL(blob);a.download="NextNearby-saved.json";
   a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000);
   note.textContent="Backup prepared. Open Saved on the other device to import it.";
  }catch{note.textContent="Could not export. Check device storage and the 8 MB limit.";}
 };
 file.onchange=async()=>{
  pending=null;merge.hidden=true;note.textContent="";
  const chosen=file.files[0];if(!chosen)return;
  try{
   check(chosen.size<=limit);
   const parsed=JSON.parse(await chosen.text());
   if(file.files[0]!==chosen)return;
   check(parsed.format==="nextnearby-v1");
   const raw=read(),groups=combine(raw,clean(parsed.data));
   const [p,t,a]=groups.map(g=>g.length);
   note.textContent="After merging you’ll have "+p+" projects, "+t+" towns and "+a+" alerts. Existing items win duplicates.";
   pending={raw,groups};merge.hidden=false;
  }catch{note.textContent="Cannot merge this file. Check the format, 8 MB limit and maximum of 10 alerts.";}
 };
 merge.onclick=()=>{
  if(!pending)return;
  const {raw,groups}=pending;
  pending=null;merge.hidden=true;
  if(JSON.stringify(read())!==JSON.stringify(raw)){
   note.textContent="Saved items changed. Preview the file again.";file.value="";return;
  }
  let written=0;
  try{
   for(const group of groups){localStorage.setItem(keys[written],JSON.stringify(group));written++;}
  }catch{
   try{
    while(written){const i=--written; if(raw[i]===null)localStorage.removeItem(keys[i]);else localStorage.setItem(keys[i],raw[i]);}
    note.textContent="Storage full. Original items restored.";
   }catch{note.textContent="Storage error. Check your saved items before retrying.";}
   file.value="";return;
  }
  location.reload();
 };
})();
