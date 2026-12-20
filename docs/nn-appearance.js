"use strict";
(()=>{
 const key="nextnearby-theme", choices=["dark","light","system"];
 function preference(){try{const value=localStorage.getItem(key);return choices.includes(value)?value:"dark"}catch{return "dark"}}
 function apply(){const value=preference();document.documentElement.dataset.nnAppearance=value;if(document.body){if(value==="system")delete document.body.dataset.theme;else document.body.dataset.theme=value;}const button=document.getElementById("appearance");if(button){button.textContent=value[0].toUpperCase()+value.slice(1);button.setAttribute("aria-label","Appearance: "+value+". Change appearance");}}
 apply();
 function init(){apply();const button=document.getElementById("appearance");if(button)button.addEventListener("click",()=>{const next=choices[(choices.indexOf(preference())+1)%choices.length];try{localStorage.setItem(key,next)}catch{}apply()});}
 if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",init,{once:true});else init();
 window.addEventListener("pageshow",apply);window.addEventListener("storage",e=>{if(!e.key||e.key===key)apply()});
})();
