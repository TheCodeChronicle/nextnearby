"use strict";
(()=>{
const key='nn-analytics-v1',day='nn-last-traffic-day';
const on=document.getElementById('on'),off=document.getElementById('off'),note=document.getElementById('result');
const blocked=()=>navigator.globalPrivacyControl||navigator.doNotTrack==='1'||navigator.doNotTrack==='yes'||window.doNotTrack==='1';
function update(){on.disabled=!!blocked();try{note.textContent=blocked()?'Analytics off: browser privacy signal takes priority.':Number(localStorage.getItem(key))>Date.now()?'Optional analytics are on.':localStorage.getItem(key)===null?'Basic page counts may be on where permitted. Optional analytics are off.':'All analytics are off.'}catch{note.textContent='Storage unavailable. Optional analytics are off.'}}
on.onclick=()=>{if(blocked())return;try{localStorage.setItem(key,String(Date.now()+90*86400000));update()}catch{note.textContent='Unable to save permission.'}};
off.onclick=()=>{try{localStorage.setItem(key,'0');localStorage.removeItem(day);update()}catch{note.textContent='Unable to save preferences.'}};
window.addEventListener('storage',update);update();
})();