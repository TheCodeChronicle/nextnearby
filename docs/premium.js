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
const areaGrid=document.createElement("div");areaGrid.className="area-county-grid";
sections[0]?.before(areaGrid);for(const section of sections)areaGrid.append(section);
const showCounties=document.createElement("button");showCounties.type="button";showCounties.className="area-show-counties";showCounties.setAttribute("aria-expanded","false");areaGrid.after(showCounties);
let allCounties=false;showCounties.addEventListener("click",()=>{allCounties=!allCounties;filter();});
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
  for(const [index,section] of sections.entries()){
    section.hidden=!section.querySelector(".town:not([hidden])")||(!q&&!allCounties&&index>=6);
    if(q&&!section.hidden)section.querySelector("details").open=true;
  }
  showCounties.hidden=!!q||sections.length<=6;
  showCounties.textContent=allCounties?"Show fewer counties":"Show all "+sections.length+" listed counties";
  showCounties.setAttribute("aria-expanded",String(allCounties));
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

;(()=>{
 const nav=document.querySelector("body > .bottom-nav,body > .town-bottom");
 if(!nav||nav.querySelector(".nn-mobile-more")||typeof HTMLDialogElement==="undefined")return;
 const links=[...nav.querySelectorAll(":scope > a")];
 if(links.length!==5)return;
 const [home,map,search,saved,regions]=links;
 const root=new URL(home.href);
 const media=matchMedia("(max-width:699px)");
 const label=[...search.childNodes].find(n=>n.nodeType===3&&n.textContent.trim());
 if(!label)return;
 const original=label.textContent;
 const more=document.createElement("button");
 more.type="button";more.className="nn-mobile-more";more.textContent="More";
 more.setAttribute("aria-haspopup","dialog");
 const icon=document.createElement("span");icon.textContent="☰";icon.setAttribute("aria-hidden","true");more.prepend(icon);
 const dialog=document.createElement("dialog");dialog.className="nn-more-dialog";
 dialog.setAttribute("aria-label","More NextNearby tools");
 const heading=document.createElement("h2");heading.textContent="Explore more";
 const close=document.createElement("button");close.type="button";close.textContent="Close";
 close.className="nn-more-close";close.addEventListener("click",()=>dialog.close());
 dialog.append(heading,close);
 const menu=document.createElement("div");menu.className="nn-more-links";
 for(const [title,path] of [
  ["Development map","map/"],["My towns","saved/#followed-towns"],["Find a town","#areas"],
  ["Latest updates","updates/"],["NextNearby Intelligence","search/#intel"],
  ["Regions","regions/"],["All counties","counties/"],["Business directory","business-verification/"],
  ["All discovery tools","#areas"]
 ]){
   const a=document.createElement("a");a.href=new URL(path,root).href;a.textContent=title;
   a.addEventListener("click",()=>dialog.close());menu.append(a);
 }
 const appearance=document.getElementById("appearance");
 if(appearance){
  const theme=document.createElement("button");theme.type="button";theme.textContent="Change appearance";
  theme.addEventListener("click",()=>{appearance.click();theme.textContent="Appearance: "+appearance.textContent});
  menu.append(theme);
 }
 dialog.append(menu);document.body.append(dialog);nav.append(more);
 more.addEventListener("click",()=>dialog.showModal());
 dialog.addEventListener("close",()=>{if(media.matches)more.focus()});
 function sync(){
  nav.dataset.mobileReady=media.matches?"true":"false";
  map.hidden=regions.hidden=media.matches;
  more.hidden=!media.matches;
  label.textContent=media.matches?"Explore":original;
  if(media.matches&&(map.hasAttribute("aria-current")||regions.hasAttribute("aria-current")))more.setAttribute("aria-current","page");
  else more.removeAttribute("aria-current");
  if(!media.matches&&dialog.open)dialog.close();
 }
 media.addEventListener("change",sync);sync();
})();
