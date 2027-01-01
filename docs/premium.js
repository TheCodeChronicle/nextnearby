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

;(()=>{const expectedOrigin='https://thecodechronicle.github.io';
if(window.nnTrafficLoading||!(location.origin===expectedOrigin||
  (expectedOrigin==='https://explorenextnearby.com'&&location.origin==='https://www.explorenextnearby.com')))return;
window.nnTrafficLoading=true;
const script=document.createElement('script');
script.src=(window.nnLegacyRoot||'/')+'traffic.js';script.referrerPolicy='no-referrer';document.head.append(script);
})();
"use strict";
(()=>{const input=document.getElementById("town-search"),cards=[...document.querySelectorAll(".town[data-town]")],sections=[...document.querySelectorAll(".region-county")],appearance=document.getElementById("appearance");if(!input||!sections.length)return;for(const section of sections){const heading=section.querySelector("h2"),grid=section.querySelector(".towns");const details=document.createElement("details"),summary=document.createElement("summary");summary.append(heading);details.append(summary,grid);section.append(details);}
const eligible=sections.filter(section=>section.dataset.hasResults!=="0");
const eligibleSet=new Set(eligible);
const areaGrid=document.createElement("div");areaGrid.className="area-county-grid";
sections[0]?.before(areaGrid);for(const section of sections)areaGrid.append(section);
const showCounties=document.createElement("button");showCounties.type="button";showCounties.className="area-show-counties";showCounties.setAttribute("aria-expanded","false");areaGrid.after(showCounties);
let allCounties=false;showCounties.addEventListener("click",()=>{allCounties=!allCounties;filter();});
const normalize = text => text.toLowerCase().replace(/['’.]/g,"").replace(/[- ]+/g," ").trim();
const indexedCards=cards.map(card=>({card,name:normalize(card.dataset.town),area:normalize(card.dataset.county),eligible:eligibleSet.has(card.closest(".region-county"))}));
const countyNames=new Set(indexedCards.map(item=>item.area));
function filter(){
  const q=normalize(input.value);
  const county=q.replace(/ county$/,"");
  const exactCounty=countyNames.has(county);
  const seen=new Set();
  for(const {card,name,area,eligible:cardEligible} of indexedCards){
    const match=cardEligible&&(exactCounty ? area===county :
      !q || area.includes(q) || (name.includes(q) && !seen.has(name)));
    card.hidden=!match;
    if(card.parentElement.classList.contains("follow-wrapper"))card.parentElement.hidden=!match;
    if(match)seen.add(name);
  }
  for(const section of sections){
    section.hidden=!eligibleSet.has(section)||!section.querySelector(".town:not([hidden])")||(!q&&!allCounties&&eligible.indexOf(section)>=6);
    if(q&&!section.hidden)section.querySelector("details").open=true;
  }
  showCounties.hidden=!!q||eligible.length<=6;
  showCounties.textContent=allCounties?"Show fewer counties":"Show all "+eligible.length+" counties with results";
  showCounties.setAttribute("aria-expanded",String(allCounties));
  document.getElementById("town-results").textContent=seen.size+
    (q?" matching locations":" distinct locations in counties with results");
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


