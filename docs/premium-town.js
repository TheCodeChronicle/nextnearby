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
