"use strict";
window.NextNearbyTowns=(()=>{
 const key="nextnearby-followed-towns-v1";
 const valid=t=>t&&typeof t.slug==="string"&&/^[a-z0-9-]{1,100}$/.test(t.slug)&&typeof t.name==="string"&&t.name.length>0&&t.name.length<=150;
 function read(){try{const raw=JSON.parse(localStorage.getItem(key)||"[]");return Array.isArray(raw)?raw.filter(valid).filter((t,i,a)=>a.findIndex(x=>x.slug===t.slug)===i):[]}catch(e){return []}}
 function toggle(t){if(!valid(t))throw Error("Invalid community");const old=read(),next=old.some(x=>x.slug===t.slug)?old.filter(x=>x.slug!==t.slug):[...old,t];localStorage.setItem(key,JSON.stringify(next));return next.some(x=>x.slug===t.slug)}
 return Object.freeze({read,toggle});
})();
(()=>{
 const home=document.getElementById("followed-home"),list=document.getElementById("followed-list"),feedback=document.getElementById("follow-feedback");
 if(!home&&!list)return;
 const buttons=[];
 function add(parent,tag,text){const n=document.createElement(tag);n.textContent=text;parent.append(n);return n}
 const query=document.getElementById("nn-followed-query"),summary=document.getElementById("nn-followed-summary");
 function render(){
  const towns=NextNearbyTowns.read(),followed=new Set(towns.map(t=>t.slug));
  if(summary)summary.textContent=towns.length+" followed "+(towns.length===1?"town":"towns");
  if(query){query.closest(".nn-followed-tools").hidden=towns.length<2;if(towns.length<2)query.value="";}
  for(const [target,base] of [[home,""],[list,"../"]]){
   if(!target)continue;
   target.replaceChildren();
   if(!towns.length){
    add(target,"p","No followed communities yet.");
    if(target===list){const link=add(target,"a","Find towns to follow");link.href="../#areas";link.className="nn-followed-empty-link"}
    continue;
   }
   const term=target===list&&query?query.value.trim().toLowerCase():"";
   const matches=towns.filter(t=>!term||t.name.toLowerCase().includes(term));
   if(!matches.length){add(target,"p","No followed towns match your search.");continue}
   for(const t of matches){
    const row=add(target,"div","");row.className="followed-card";
    const link=add(row,"a",t.name);link.href=base+t.slug+"/";
    if(target===list){
     row.classList.add("nn-followed-town");
     link.className="nn-followed-name";
     const actions=add(row,"div","");actions.className="nn-followed-card-actions";
     const explore=add(actions,"a","Explore town →");explore.href=base+t.slug+"/";
     const remove=add(actions,"button","Unfollow");remove.type="button";remove.setAttribute("aria-label","Unfollow "+t.name);remove.addEventListener("click",()=>change(t));
    }else{
     const remove=add(row,"button","Unfollow");remove.type="button";remove.addEventListener("click",()=>change(t));
    }
   }
  }
  for(const [b,t] of buttons){const active=followed.has(t.slug),pressed=String(active);if(b.getAttribute("aria-pressed")!==pressed){b.textContent=active?"✓ Following":"+ Follow";b.setAttribute("aria-pressed",pressed)}}
 }
 if(query)query.addEventListener("input",render);
 function change(t){
  try{
   const active=NextNearbyTowns.toggle(t);
   if(feedback)feedback.textContent=t.name+(active?" added to My Towns.":" removed from My Towns.");
   render();
   if(!active){
    const key="nextnearby-snapshot-v1";
    const snapshot=JSON.parse(localStorage.getItem(key)||"null");
    if(snapshot?.towns?.includes(t.slug)){
     snapshot.towns=snapshot.towns.filter(slug=>slug!==t.slug);
     if(snapshot.towns.length)localStorage.setItem(key,JSON.stringify(snapshot));
     else localStorage.removeItem(key);
    }
   }
   window.dispatchEvent(new CustomEvent("nextnearby-town",{detail:{town:t,active}}));
  }catch{
   const message="Unable to update town tracking. Check browser storage.";
   if(feedback)feedback.textContent=message;else window.alert(message);
  }
 }
 window.addEventListener("storage",e=>{if(!e.key||e.key==="nextnearby-followed-towns-v1")render();});
 window.addEventListener("nextnearby-town",render);
 window.addEventListener("pageshow",e=>{if(e.persisted)render();});
 if(home){for(const card of document.querySelectorAll(".town[data-town]")){const href=card.getAttribute("href")||"",slug=href.replace(/\/$/,"");if(!/^[a-z0-9-]{1,100}$/.test(slug)||slug.endsWith("-county")||/ county$/i.test(card.dataset.town))continue;const t={slug,name:card.dataset.town},button=document.createElement("button");button.type="button";button.className="follow-town";const wrap=document.createElement("div");wrap.className="follow-wrapper";card.before(wrap);wrap.append(card,button);buttons.push([button,t]);button.addEventListener("click",()=>change(t));}}
 render();
})();
