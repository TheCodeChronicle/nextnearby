"use strict";
;(()=>{
 let nav=document.querySelector("body > .bottom-nav,body > .town-bottom");
 if(!nav){nav=document.createElement("nav");nav.className="nn-shared-nav";nav.setAttribute("aria-label","Main navigation");for(const [label,path,symbol] of [["Home","/","⌂"],["Map","/map/","◎"],["Search","/search/","⌕"],["Saved","/saved/","♡"],["Regions","/regions/","◇"]]){const a=document.createElement("a");a.href=path;const icon=document.createElement("span");icon.setAttribute("aria-hidden","true");icon.textContent=symbol;a.append(icon,label);if(location.pathname===path)a.setAttribute("aria-current","page");nav.append(a);}document.body.append(nav);document.body.classList.add("nn-has-shared-nav");}
 if(!nav||nav.querySelector(".nn-mobile-more")||typeof HTMLDialogElement==="undefined")return;
 const links=[...nav.querySelectorAll(":scope > a")];
 if(links.length!==5)return;
 const byPath=path=>links.find(a=>new URL(a.href).pathname.replace(/\/$/,"")===path);
 const home=byPath(""),map=byPath("/map"),search=byPath("/search"),saved=byPath("/saved"),regions=byPath("/regions");
 if(!home||!map||!search||!saved||!regions)return;
 const premiumHome=!!document.querySelector('main[data-design="premium-v5"]');
 if(premiumHome){saved.replaceChildren(document.createTextNode("My Towns"));saved.href="/saved/#followed-towns";}
 const root=new URL(home.href);
 const media=matchMedia("(max-width:699px)");
 const label=[...search.childNodes].find(n=>n.nodeType===3&&n.textContent.trim());
 if(!label)return;
 const original=label.textContent;
 const icons={Home:"M3 10l9-7 9 7v11h-6v-7H9v7H3z",Map:"M3 5l6-2 6 2 6-2v16l-6 2-6-2-6 2zM9 3v16M15 5v16",Explore:"M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20zm4-14-2 6-6 2 2-6z",Saved:"M20 5a5 5 0 0 0-8 1 5 5 0 0 0-8-1c-5 5 1 10 8 16 7-6 13-11 8-16z",More:"M4 6h16M4 12h16M4 18h16"};
 function outline(key){const n=document.createElementNS("http://www.w3.org/2000/svg","svg");n.setAttribute("viewBox","0 0 24 24");n.setAttribute("aria-hidden","true");n.classList.add("nn-nav-icon");const p=document.createElementNS(n.namespaceURI,"path");p.setAttribute("d",icons[key]);n.append(p);return n}
 for(const [link,key] of [[home,"Home"],[map,"Map"],[search,"Explore"],[saved,"Saved"]]){const old=link.querySelector(":scope > span, :scope > svg");if(old)old.replaceWith(outline(key));else link.prepend(outline(key));}
 nav.insertBefore(search,map);
 const more=document.createElement("button");
 more.type="button";more.className="nn-mobile-more";more.textContent="More";
 more.setAttribute("aria-haspopup","dialog");
 const icon=document.createElement("span");icon.textContent="☰";icon.setAttribute("aria-hidden","true");more.prepend(outline("More"));
 const dialog=document.createElement("dialog");dialog.className="nn-more-dialog";
 dialog.setAttribute("aria-label","More NextNearby tools");
 const heading=document.createElement("h2");heading.textContent="Explore more";
 const close=document.createElement("button");close.type="button";close.textContent="Close";
 close.className="nn-more-close";close.addEventListener("click",()=>dialog.close());
 dialog.append(heading,close);
 const menu=document.createElement("div");menu.className="nn-more-links";
 const groups=[
 ["Discover your community", [["Coming Around Me","nearby/"],["Development map","map/"],["Find a town","/#areas"],["Opening calendar","opening-calendar/"]]],
 ["Stay informed", [["My Towns","saved/#followed-towns"],["Latest updates","updates/"],["Local insights","search/#intel"]]],
 ["Directories and resources", [["Browse categories","projects/"],["Regions","regions/"],["All counties","counties/"],["Business directory","business-verification/"],["Real estate resources","real-estate/"],["All discovery tools","/#areas"]]],
 ["Website information", [["Advertise with us","advertise/"],["About NextNearby","about/"],["Contact","contact/"],["FAQ","faq/"],["Privacy Policy","privacy/"],["Cookie Preferences","privacy/#preferences"]]]
 ];
 for(const [name,items] of groups){
   const section=document.createElement("section");section.className="nn-more-group";
   const title=document.createElement("h3");title.textContent=name;section.append(title);
   for(const [label,path] of items){const a=document.createElement("a");a.href=new URL(path,root).href;a.textContent=label;a.addEventListener("click",()=>dialog.close());section.append(a);}
   menu.append(section);
 }
 const appearance=document.getElementById("appearance");
 if(appearance){
  const theme=document.createElement("button");theme.type="button";theme.textContent="Change appearance";
  theme.addEventListener("click",()=>{appearance.click();theme.textContent="Appearance: "+appearance.textContent});
  menu.append(theme);
 }
 dialog.append(menu);document.body.append(dialog);nav.append(more);
 more.addEventListener("click",()=>dialog.showModal());
 dialog.addEventListener("close",()=>{more.focus()});
 function sync(){
  nav.dataset.mobileReady=media.matches?"true":"false";
  map.hidden=false;regions.hidden=true;
  more.hidden=false;
  label.textContent="Explore";
  if(regions.hasAttribute("aria-current"))more.setAttribute("aria-current","page");
  else more.removeAttribute("aria-current");
  
 }
 media.addEventListener("change",sync);sync();
})();
