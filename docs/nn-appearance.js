"use strict";
(()=>{
 const key="nextnearby-theme", choices=["dark","light","system"];
 let fallback="dark";function preference(){try{const value=localStorage.getItem(key);return choices.includes(value)?value:fallback}catch{return fallback}}
 function apply(){const value=preference();document.documentElement.dataset.nnAppearance=value;if(document.body){if(value==="system")delete document.body.dataset.theme;else document.body.dataset.theme=value;}const button=document.getElementById("appearance");if(button){button.textContent=value[0].toUpperCase()+value.slice(1);button.setAttribute("aria-label","Appearance: "+value+". Change appearance");}}
 apply();
 function init(){apply();let button=document.getElementById("appearance");if(!button&&(document.body.classList.contains("nn-legacy-theme")||document.body.classList.contains("nearby-page"))){button=document.createElement("button");button.id="appearance";button.type="button";button.className="nn-legacy-appearance";document.body.prepend(button);apply();}if(button)button.addEventListener("click",()=>{const next=choices[(choices.indexOf(preference())+1)%choices.length];fallback=next;try{localStorage.setItem(key,next)}catch{}apply()});}
 if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",init,{once:true});else init();
 window.addEventListener("pageshow",apply);window.addEventListener("storage",e=>{if(!e.key||e.key===key)apply()});
})();
