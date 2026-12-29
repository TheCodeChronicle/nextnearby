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


/* Town discovery actions; retain original sections and source links. */
;(()=>{
 if(!document.body.classList.contains('premium-town'))return;
 const header=document.querySelector('.wrap > header'),nav=header?.querySelector('nav.nav');
 if(!header||!nav||header.querySelector('.nn-town-actions'))return;
 const es=document.documentElement.lang.toLowerCase().startsWith('es');
 const t=(en,sp)=>es?sp:en;
 const root=new URL('../',new URL(location.pathname,location.origin));
 const actions=document.createElement('div');actions.className='nn-town-actions';
 const town=decodeURIComponent(location.pathname.replace(/\/index\.html$/,'').replace(/\/$/,'').split('/').pop()||'');
 const name=town.split('-').map(s=>s.charAt(0).toUpperCase()+s.slice(1)).join(' ');
 const link=(label,path,params)=>{const a=document.createElement('a');const u=new URL(path,root);if(params)u.searchParams.set('town',name);a.href=u.href;a.textContent=label;actions.append(a);};
 link(t('Explore map','Explorar mapa'),'map/',true);
 link(t('Opening calendar','Calendario de aperturas'),'opening-calendar/',true);
 const share=document.createElement('button');share.type='button';share.textContent=t('Share town','Compartir municipio');
 const feedback=document.createElement('span');feedback.setAttribute('role','status');feedback.className='nn-town-feedback';
 share.addEventListener('click',async()=>{
  const url=document.querySelector('link[rel=canonical]')?.href||location.origin+location.pathname;
  try{if(navigator.share){await navigator.share({title:document.title,url});return;}if(!navigator.clipboard)throw Error();await navigator.clipboard.writeText(url);feedback.textContent=t('Link copied','Enlace copiado');}
  catch(e){if(e.name==='AbortError')return;feedback.textContent=t('Copy this link: ','Copia este enlace: ')+url;}
 });
 actions.append(share,feedback);nav.before(actions);
 const preview=document.querySelector('.business-preview');
 if(preview&&!preview.id){preview.id='upcoming-businesses';const a=document.createElement('a');a.href='#upcoming-businesses';a.textContent=t('New businesses','Nuevos negocios');nav.prepend(a);}
 for(const [id,label] of [['town-centers',t('Shopping centers','Centros comerciales')],['town-calendar',t('Opening calendar','Calendario de aperturas')],['town-about',t('About this town','Sobre el municipio')]]){
  if(!document.getElementById(id))continue;
  const a=document.createElement('a');a.href='#'+id;a.textContent=label;nav.append(a);
 }
 const townName=document.querySelector('.kicker')?.textContent.split(',')[0]?.trim();
 if(townName){
  for(const a of actions.querySelectorAll('a')){
   const url=new URL(a.href);if(url.searchParams.has('town')){url.searchParams.set('town',townName);a.href=url.href;}
  }
 }

// Link existing recorded totals to the relevant evidence, without changing counts.
 const stats=header.querySelector('.stats');
 if(stats){
  const businessSection=document.getElementById('businesses');
  for(const stat of stats.querySelectorAll('.stat')){
   const label=stat.querySelector('span')?.textContent||'';
   const target=/housing|homes|residential|viviendas/i.test(label)?'homes':/business|construction|negocio|construcci/i.test(label)&&businessSection?'businesses':null;
   if(!target||!document.getElementById(target)||stat.querySelector('a'))continue;
   const a=document.createElement('a');a.href='#'+target;a.className='nn-stat-link';a.textContent=t('View records','Ver registros');stat.append(a);
  }
 }
 // Filter the existing business preview by its published status.
 if(preview){
  const cards=[...preview.querySelectorAll('.listing-grid > a')];
  const groups=[...new Set(cards.map(a=>a.querySelector('small')?.textContent.trim()).filter(Boolean))];
  if(groups.length>1&&!preview.querySelector('.nn-town-status-filter')){
   const label=document.createElement('label');label.className='nn-town-status-filter';label.textContent=t('Business status','Estado del negocio');
   const select=document.createElement('select');
   for(const value of ['',...groups]){const opt=document.createElement('option');opt.value=value;opt.textContent=value||t('All statuses','Todos los estados');select.append(opt);}
   const count=document.createElement('span');count.setAttribute('role','status');
   function filter(){let n=0;for(const card of cards){card.hidden=!!select.value&&card.querySelector('small')?.textContent.trim()!==select.value;if(!card.hidden)n++;}count.textContent=n+' '+t('shown','mostrados');}
   select.addEventListener('change',filter);label.append(select,count);preview.querySelector('.listing-grid').before(label);filter();
  }
 }
 nav.classList.add('nn-town-section-nav');
 const changes=header.querySelector('.changes');
 if(changes&&!changes.id){changes.id='recent-town-updates';const a=document.createElement('a');a.href='#recent-town-updates';a.textContent=t('Recent changes','Cambios recientes');nav.append(a);}
})();
