"use strict";
window.NextNearbyFavorites=(()=>{
 const key="nextnearby-saved-v1",reviewKey="nextnearby-reviewed-v1";
 const valid=id=>typeof id==="string"&&/^[a-f0-9]{32}$/.test(id);
 function read(){
  const raw=localStorage.getItem(key);
  if(!raw)return [];
  const data=JSON.parse(raw);
  if(!Array.isArray(data))throw Error("Invalid saved data");
  return [...new Set(data.filter(valid))];
 }
 function has(id){try{return read().includes(id);}catch{return false;}}
 function baseline(row){
  return {name:row.name,town:row.town,stage:row.stage==="propsoed"?"proposed":row.stage||"",
   missing:false,source:typeof row.opening_source==="string"&&row.opening_source.startsWith("https://")?row.opening_source:""};
 }
 function toggle(id,row,desired){
  if(!valid(id)||(row&&row.id!==id))throw Error("Invalid ID");
  const original=localStorage.getItem(key),ids=read(),present=ids.includes(id);
  if(desired===present)return present;
  const next=present?ids.filter(x=>x!==id):[...ids,id];
  if(next.length>5000)throw Error("Saved limit reached");
  const reviews=JSON.parse(localStorage.getItem(reviewKey)||"{}");
  if(!reviews||typeof reviews!=="object"||Array.isArray(reviews))throw Error("Invalid review data");
  if(!present&&row)reviews[id]=baseline(row);
  else delete reviews[id];
  localStorage.setItem(key,JSON.stringify(next));
  try{localStorage.setItem(reviewKey,JSON.stringify(reviews));}
  catch(error){
   if(original===null)localStorage.removeItem(key);
   else localStorage.setItem(key,original);
   throw error;
  }
  return !present;
 }
 return Object.freeze({read,has,toggle,baseline});
})();
