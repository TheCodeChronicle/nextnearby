/* legacy-start */
;(()=>{
 const prefix=['/nextnearby/','/wake-watch/'].find(p=>location.pathname.startsWith(p));
 if(location.origin!=='https://thecodechronicle.github.io'||!prefix)return;
 window.nnLegacyRoot=prefix;
 const target='https://nextnearby.onrender.com'+location.pathname.slice(prefix.length-1)+location.search+location.hash;
 let saved=true;
 try{saved=['nextnearby-saved-v1','nextnearby-followed-towns-v1','nextnearby-searches-v1'].some(k=>localStorage.getItem(k)&&localStorage.getItem(k)!=='[]')}catch{}
 if(!saved&&!location.pathname.startsWith(prefix+'saved/')){
   window.nnTrafficLoading=true;
   location.replace(target);
   return;
 }
 const bar=document.createElement('aside');
 bar.style.cssText='padding:16px;background:#e4f7f3;color:#103843;text-align:center;font:16px/1.5 system-ui';
 bar.append('NextNearby has moved. Your saved lists stay here until you transfer them. ');
 for(const [label,href] of [['Download a backup',prefix+'saved/'],['Import on the new site','https://nextnearby.onrender.com/saved/'],['Continue to NextNearby',target]]){
 const link=document.createElement('a');link.textContent=label;link.href=href;
 link.style.cssText='color:#005b53;text-decoration:underline;display:inline-block;padding:5px 9px';bar.append(link);
 }
 document.body.prepend(bar);
})();
/* legacy-end */

;(()=>{if(location.origin!=='https://thecodechronicle.github.io'||window.nnTrafficLoading)return;
window.nnTrafficLoading=true;
const script=document.createElement('script');
script.src=(window.nnLegacyRoot||'/')+'traffic.js';script.referrerPolicy='no-referrer';document.head.append(script);
})();
"use strict";(()=>{const button=document.getElementById("appearance");if(!button)return;let theme="system";try{theme=localStorage.getItem("nextnearby-theme")||"system"}catch(e){}if(!["system","light","dark"].includes(theme))theme="system";function apply(){if(theme==="system")delete document.body.dataset.theme;else document.body.dataset.theme=theme;button.textContent=theme[0].toUpperCase()+theme.slice(1);button.setAttribute("aria-label","Appearance: "+theme+". Change appearance");}button.addEventListener("click",()=>{theme=["system","light","dark"][(["system","light","dark"].indexOf(theme)+1)%3];try{localStorage.setItem("nextnearby-theme",theme)}catch(e){}apply()});apply()})();