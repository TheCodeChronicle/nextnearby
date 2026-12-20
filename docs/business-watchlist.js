"use strict";
const nnBusinessId=id=>typeof id==="string"&&/^[a-z0-9-]{1,150}$/.test(id);
function nnBusinessRead(raw){try{const a=JSON.parse(raw||"[]");return Array.isArray(a)?[...new Set(a.filter(nnBusinessId))].slice(0,1000):[]}catch{return []}}
function nnBusinessToggle(ids,id){if(!nnBusinessId(id))throw Error("Invalid business");if(ids.includes(id))return ids.filter(x=>x!==id);if(ids.length>=1000)throw Error("Watchlist full");return [...ids,id]}
if(typeof document!=="undefined")(()=>{
 const key="nextnearby-business-watchlist-v1",buttons=[...document.querySelectorAll("[data-watch-business]")],list=document.getElementById("business-watchlist-results"),status=document.getElementById("business-watchlist-status");
 if(!buttons.length&&!list)return;
 let ids=[],rows=null;
 const add=(p,t,v)=>{const n=document.createElement(t);n.textContent=v;p.append(n);return n};
 function read(){try{ids=nnBusinessRead(localStorage.getItem(key))}catch{ids=[]}}
 function render(){for(const b of buttons){const active=ids.includes(b.dataset.watchBusiness);b.textContent=active?"✓ Watching":"Watch business";b.setAttribute("aria-pressed",String(active))}
 if(!list||!rows)return;list.replaceChildren();const by=new Map(rows.map(r=>[r.id,r]));
 for(const id of ids){const r=by.get(id),a=add(list,"article","");if(r){add(a,"a",r.name+" — "+r.town).href="/businesses/"+id+"/";add(a,"p",({open:"Reported open",coming_soon:"Coming soon",announced:"Announced",approved:"Approved",under_review:"Under review",proposed:"Proposed"}[r.status]||"Recorded status unavailable")+" · Source checked "+(r.verified||"unknown"));}else add(a,"p","Saved business no longer in published registry.");const b=add(a,"button","Remove");b.type="button";b.addEventListener("click",()=>toggle(id,b));}
 if(!ids.length)add(list,"p","No watched businesses yet.");if(status)status.textContent=ids.length+" watched businesses";}
 function toggle(id,b){try{const next=nnBusinessToggle(nnBusinessRead(localStorage.getItem(key)),id);localStorage.setItem(key,JSON.stringify(next));ids=next;render()}catch{b.textContent="Could not save — try again";}}
 for(const b of buttons)b.addEventListener("click",()=>toggle(b.dataset.watchBusiness,b));
 window.addEventListener("storage",()=>{read();render()});window.addEventListener("pageshow",()=>{read();render()});read();render();
 if(list)fetch("/business-verification/registry.json",{cache:"no-cache"}).then(r=>{if(!r.ok)throw Error();return r.json()}).then(d=>{if(!Array.isArray(d.businesses))throw Error();rows=d.businesses.filter(r=>r&&nnBusinessId(r.id)&&typeof r.name==="string"&&typeof r.town==="string");render()}).catch(()=>{status.textContent="Business records could not load. Your watchlist is still saved on this device.";});
})();
