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
  ["All discovery tools","#explore-directory"]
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

/* Keep all municipal evidence available; disclose long sections on phones. */
;(()=>{
 if(!document.body.classList.contains("premium-town"))return;
 const media=matchMedia("(max-width:699px)");
 const items=[];
 for(const id of ["businesses","homes","meetings","agendas"]){
  const section=document.getElementById(id);
  if(!section||section.tagName!=="SECTION")continue;
  const heading=section.querySelector(":scope > h2");
  if(!heading)continue;
  const details=document.createElement("details");
  details.className="nn-town-section";
  const summary=document.createElement("summary");
  summary.textContent=heading.textContent;
  const count=section.querySelectorAll(".card").length;
  if(count){
   const badge=document.createElement("span");badge.textContent=String(count);
   badge.className="nn-town-count";summary.append(badge);
  }
  section.before(details);details.append(summary,section);
  items.push({details,section,id});
 }
 function sync(){
  for(const {details,section,id} of items){
   if(media.matches){
    if(section.parentNode!==details)details.append(section);
    details.hidden=false;
    details.open=id==="businesses"||location.hash==="#"+id;
   }else{
    details.before(section);details.hidden=true;
   }
  }
 }
 function reveal(){
  if(!media.matches)return;
  const target=document.getElementById(location.hash.slice(1));
  const item=items.find(i=>target&&(i.section===target||i.section.contains(target)));
  if(item){item.details.open=true;requestAnimationFrame(()=>target.scrollIntoView({block:"start"}));}
 }
 media.addEventListener("change",sync);
 window.addEventListener("hashchange",reveal);
 // Clicking the current fragment also needs to reopen a closed section.
 document.addEventListener("click",e=>{
  const a=e.target.closest('a[href^="#"]');
  if(!a||!media.matches)return;
  const item=items.find(i=>a.hash==="#"+i.id);
  if(item)item.details.open=true;
 });
 sync();reveal();
})();
