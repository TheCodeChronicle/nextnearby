"use strict";
;(()=>{
 let nav=document.querySelector("body > .bottom-nav,body > .town-bottom");
 if(!nav){nav=document.createElement("nav");nav.className="nn-shared-nav";nav.setAttribute("aria-label","Main navigation");for(const [label,path,symbol] of [["Home","/","⌂"],["Map","/map/","◎"],["Search","/search/","⌕"],["Saved","/saved/","♡"],["Regions","/regions/","◇"]]){const a=document.createElement("a");a.href=path;const icon=document.createElement("span");icon.setAttribute("aria-hidden","true");icon.textContent=symbol;a.append(icon,label);if(location.pathname===path)a.setAttribute("aria-current","page");nav.append(a);}document.body.append(nav);document.body.classList.add("nn-has-shared-nav");}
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
  ["Coming Around Me","nearby/"],["Development map","map/"],["My Towns","saved/#followed-towns"],["Browse categories","projects/"],["Opening calendar","opening-calendar/"],["Find a town","#areas"],
  ["Latest updates","updates/"],["NextNearby Intelligence","search/#intel"],["Real Estate Intelligence","real-estate/"],
  ["Regions","regions/"],["All counties","counties/"],["Business directory","business-verification/"],
  ["About NextNearby","about/"],["Contact","contact/"],["FAQ","faq/"],["Privacy Policy","privacy/"],["Cookie Preferences","privacy/#preferences"],["All discovery tools","#areas"]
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
