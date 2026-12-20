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
"use strict";
(()=>{const input=document.getElementById("town-search"),cards=[...document.querySelectorAll(".town[data-town]")],sections=[...document.querySelectorAll(".region-county")],appearance=document.getElementById("appearance");let theme="system";try{theme=localStorage.getItem("nextnearby-theme")||"system"}catch(e){}if(!["system","light","dark"].includes(theme))theme="system";function apply(){if(theme==="system")delete document.body.dataset.theme;else document.body.dataset.theme=theme;appearance.textContent=theme[0].toUpperCase()+theme.slice(1);appearance.setAttribute("aria-label","Appearance: "+theme+". Change appearance");}appearance.addEventListener("click",()=>{theme=["system","light","dark"][(["system","light","dark"].indexOf(theme)+1)%3];try{localStorage.setItem("nextnearby-theme",theme)}catch(e){}apply()});apply();for(const section of sections){const heading=section.querySelector("h2"),grid=section.querySelector(".towns");const details=document.createElement("details"),summary=document.createElement("summary");summary.append(heading);details.append(summary,grid);section.append(details);}
const normalize = text => text.toLowerCase().replace(/['’.]/g,"").replace(/[- ]+/g," ").trim();
function filter(){
  const q=normalize(input.value);
  const county=q.replace(/ county$/,"");
  const exactCounty=cards.some(c=>normalize(c.dataset.county)===county);
  const seen=new Set();
  for(const card of cards){
    const name=normalize(card.dataset.town), area=normalize(card.dataset.county);
    const match=exactCounty ? area===county :
      !q || area.includes(q) || (name.includes(q) && !seen.has(name));
    card.hidden=!match;
    if(card.parentElement.classList.contains("follow-wrapper"))card.parentElement.hidden=!match;
    if(match)seen.add(name);
  }
  for(const section of sections){
    section.hidden=!section.querySelector(".town:not([hidden])");
    if(q&&!section.hidden)section.querySelector("details").open=true;
  }
  document.getElementById("town-results").textContent=seen.size+
    (q?" matching locations":" distinct locations in regional directories");
}
input.addEventListener("input",filter);
filter();
})();

;(()=>{
 const main=document.querySelector("main");
 if(!main||!main.querySelector(".business-preview"))return;
 const mobile=matchMedia("(max-width:699px)");
 const panels=[];
 for(const section of main.querySelectorAll(":scope > .business-discovery,:scope > .discovery,:scope > .more-sources")){
   const heading=section.querySelector("h2");
   if(!heading)continue;
   const details=document.createElement("details");
   details.className="mobile-home-panel";
   const summary=document.createElement("summary");
   summary.textContent=heading.textContent;
   section.before(details);
   details.append(summary,section);
   panels.push({details,section});
 }
 function layout(){
   for(const {details,section} of panels){
     if(mobile.matches){if(section.parentNode!==details)details.append(section);details.hidden=false}
     else{details.before(section);details.hidden=true}
   }
 }
 mobile.addEventListener("change",layout);
 layout();
})();
