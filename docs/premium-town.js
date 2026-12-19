
;(()=>{if(location.origin!=='https://thecodechronicle.github.io'||window.nnTrafficLoading)return;
window.nnTrafficLoading=true;
const script=document.createElement('script');
script.src='/wake-watch/traffic.js';script.referrerPolicy='no-referrer';document.head.append(script);
})();
"use strict";(()=>{const button=document.getElementById("appearance");if(!button)return;let theme="system";try{theme=localStorage.getItem("nextnearby-theme")||"system"}catch(e){}if(!["system","light","dark"].includes(theme))theme="system";function apply(){if(theme==="system")delete document.body.dataset.theme;else document.body.dataset.theme=theme;button.textContent=theme[0].toUpperCase()+theme.slice(1);button.setAttribute("aria-label","Appearance: "+theme+". Change appearance");}button.addEventListener("click",()=>{theme=["system","light","dark"][(["system","light","dark"].indexOf(theme)+1)%3];try{localStorage.setItem("nextnearby-theme",theme)}catch(e){}apply()});apply()})();