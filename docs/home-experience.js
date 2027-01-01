(()=>{
'use strict';
const $=s=>document.querySelector(s),header=$('.premium-header'),main=$('main'),search=$('.global-search'),footer=$('footer');
if(!header||!main||!search||!footer||!window.NextNearbyTowns)return;
const es=()=>document.documentElement.lang==='es';
const tr=(en,sp)=>es()?sp:en;
const node=(parent,tag,label,href)=>{
 const el=document.createElement(tag);
 if(label)el.textContent=label;
 if(href)el.href=href;
 if(tag==='button')el.type='button';
 parent.append(el);return el;
};
const block=(parent,id,tag='section')=>{
 const el=node(parent,tag);el.className='nn-hub';el.id=id;el.translate=false;return el;
};
const nav=block(header,'nn-links','nav'),pill=node(header,'button'),lead=node(header,'a',null,'/report-update/');
pill.id='nn-town-count';lead.id='nn-lead';pill.translate=lead.translate=false;
const ad=$('.nn-header-advertise');
if(ad)footer.append(ad);
const modes=block(main,'nn-modes','nav');search.after(modes);
const radar=block(main,'nn-radar');search.closest('.hero').after(radar);
const title=node(radar,'h2'),intro=node(radar,'span'),choose=node(radar,'button'),unread=node(radar,'button');
const my=$('#my-towns');radar.after(my);
pill.onclick=()=>{my.hidden=!my.hidden;pill.setAttribute('aria-expanded',String(!my.hidden));(my.hidden?radar:my).scrollIntoView({block:'center'})};
pill.setAttribute('aria-controls','my-towns');
choose.onclick=()=>{const input=$('#town-search'),group=input.closest('details');if(group)group.open=true;location.hash='areas';input.focus();input.scrollIntoView({block:'center'})};
let activity;
window.addEventListener('nn-activity',e=>{activity=e.detail;labelActivity()});
function labelActivity(){
 unread.textContent=activity?.started?activity.count+tr(' unread',' sin leer'):tr('View activity →','Ver actividad →');
}
unread.onclick=()=>{
 const feed=$('#community-feed'),panel=feed.closest('details'),select=$('#community-activity');
 if(panel)panel.open=true;
 if(select){select.value=activity?.started?'review':'all';select.dispatchEvent(new Event('change'));select.focus()}
 feed.scrollIntoView();
};
const picks=block(main,'nn-highlights');my.after(picks);
const heading=node(picks,'h2'),tools=node(picks,'div'),filter=node(tools,'select'),tabs=node(tools,'div'),grid=node(picks,'div');
const follow=node(tools,'button');follow.id='nn-follow-choice';
const townButtons=new Map();
for(const el of document.querySelectorAll('.follow-wrapper .town[data-town]')){
 const button=el.parentElement.querySelector('.follow-town');
 if(button)townButtons.set(el.dataset.town,button);
}
follow.onclick=()=>townButtons.get(filter.value)?.click();
grid.className='nn-picks';grid.setAttribute('aria-live','polite');
const explore=block(main,'nn-explore','nav');picks.after(explore);
const meetings=block(main,'nn-meetings','details');explore.after(meetings);
const meetingLabel=node(meetings,'summary');
const upcoming=new Map();
for(const town of document.querySelectorAll('.town[data-town]')){
 if(!/upcoming meetings?|próximas reuniones|reuniones próximas/i.test(town.textContent)||!/^\/?[a-z0-9-]+\/$/.test(town.getAttribute('href')))continue;
 upcoming.set(town.dataset.town,town.href+'#meetings');
}
for(const [name,url] of [...upcoming].sort(([a],[b])=>a.localeCompare(b)))node(meetings,'a',name,url);
meetings.hidden=!upcoming.size;
const regions=block(main,'nn-regions','nav');meetings.after(regions);
const partner=$('.nn-partner-invitation');
if(partner)regions.after(partner);
const badge=block(footer,'opening-badge','details'),summary=node(badge,'summary'),note=node(badge,'p'),business=node(badge,'select'),image=node(badge,'img'),code=node(badge,'textarea'),copy=node(badge,'button'),msg=node(badge,'p');
msg.role='status';code.readOnly=true;image.width=260;image.height=58;
const badgeLink=node(footer,'a',null,'#opening-badge');badgeLink.translate=false;
badgeLink.onclick=()=>badge.open=true;
function reveal(){if(location.hash==='#opening-badge')badge.open=true}
reveal();window.addEventListener('hashchange',reveal);
function embed(){
 const row=data.find(x=>x.url===business.value&&x.source);if(!row)return;
 const a=document.createElement('a');a.href=new URL(row.url,location.origin).href;
 image.src='/open-badges/'+row.url.split('/')[2]+'.svg';
 image.alt=row.name+' · NextNearby · '+row.date;
 const img=image.cloneNode();img.src=image.src;img.referrerPolicy='no-referrer';a.append(img);
 code.value=a.outerHTML;msg.textContent='';
}
business.onchange=embed;
copy.onclick=async()=>{try{await navigator.clipboard.writeText(code.value);msg.textContent=tr('Copied','Copiado')}catch{code.focus();code.select();msg.textContent=tr('Select Copy','Elige Copiar')}};
let data=[],stage='all',state='loading';
const labels={all:['All','Todo'],coming_soon:['Coming soon','Próximamente'],approved:['Approved','Aprobado'],under_review:['Under review','En revisión'],open:['✓ Verified open','✓ Apertura verificada']};
function paint(){
 const towns=NextNearbyTowns.read(),names=new Set(towns.map(x=>x.name));
 pill.textContent=tr('My Towns','Mis municipios')+' ('+towns.length+')';
 pill.setAttribute('aria-expanded',String(!my.hidden));
 intro.textContent=towns.length?towns.slice(0,3).map(x=>x.name).join(' · '):tr('Follow a town for local updates on this device.','Sigue un municipio para ver novedades en este dispositivo.');
 follow.hidden=!townButtons.has(filter.value);
 follow.textContent=names.has(filter.value)?tr('Unfollow','Dejar de seguir'):tr('+ Follow town','+ Seguir municipio');
 grid.replaceChildren();
 for(const b of tabs.children)b.setAttribute('aria-pressed',String(stage===b.value));
 const rows=data.filter(x=>(!filter.value||x.town===filter.value)&&(stage==='all'||stage===x.status)).sort((a,b)=>Number(names.has(b.town))-Number(names.has(a.town)));
 if(!rows.length)node(grid,'p',state==='loading'?tr('Loading…','Cargando…'):state==='failed'?tr('Highlights unavailable.','Destacados no disponibles.'):tr('No matches. Try All.','Sin resultados. Prueba Todo.'));
 for(const r of rows.slice(0,6)){
  const card=node(grid,'article'),status=node(card,'small',tr(...labels[r.status]));
  status.className=r.status;
  const help={
   open:['Open when checked. See the source below.','Abierto al verificar la fuente. Consulta el enlace.'],
   approved:['Approved plans do not guarantee an opening.','Un plan aprobado no garantiza la apertura.'],
   under_review:['A decision is still pending.','Aún no hay una decisión.'],
   coming_soon:['An opening is planned. Timing can change.','La apertura está prevista. La fecha puede cambiar.']
  };
  const info=node(card,'details');
  node(info,'summary',tr('What this means','Qué significa'));
  node(info,'span',tr(...help[r.status]));

  node(node(card,'h3'),'a',r.name,r.url);
  node(card,'span',r.town);card.append(info);
  if(r.source)node(card,'a',tr('Checked ','Verificado ')+r.date+' ↗',r.source);
  else node(card,'small',r.key?tr('Filing update ','Actualización ')+r.date:tr('Opening date unconfirmed','Fecha sin confirmar'));
 }
}
function links(parent,items){
 parent.replaceChildren();
 for(const [href,en,sp] of items)node(parent,'a',tr(en,sp),href);
}
const accounts=header.querySelector('.nn-account-actions');
function language(){
 links(nav,[['#nn-explore','Explore','Explorar'],['/business-discovery/','Businesses','Negocios'],['/search/','Developments','Proyectos'],['/regions/','Regions','Regiones'],['/map/','Map','Mapa']]);
 if(accounts)nav.append(accounts);
 lead.textContent=tr('Submit lead','Enviar pista');
 links(modes,[['/nearby/','◎ Near me','◎ Cerca de mí'],['#areas','Choose town','Elegir municipio'],['#browse-categories','Categories','Categorías'],['/opening-calendar/','Openings','Aperturas']]);
 title.textContent=tr('My Towns','Mis municipios');choose.textContent=tr('Find towns','Buscar municipios');labelActivity();
 heading.textContent=tr('Openings & filings','Aperturas y solicitudes');
 filter.setAttribute('aria-label',tr('Filter highlights by town','Filtrar por municipio'));
 if(filter.options.length)filter.options[0].text=tr('All towns','Todos los municipios');
 tabs.replaceChildren();
 for(const key of ['all','coming_soon','approved','under_review','open']){
  const b=node(tabs,'button',tr(...labels[key]));b.value=key;b.onclick=()=>{stage=key;paint()};
 }
 links(explore,[['/map/','Explore map ↗','Explorar mapa ↗'],['/radar/','Filings & hearings ↗','Solicitudes y audiencias ↗'],['/updates/','Latest changes ↗','Cambios recientes ↗']]);
 meetingLabel.textContent=tr('Upcoming meetings','Próximas reuniones')+' ('+upcoming.size+')';
 links(regions,[['/regions/nc-triangle/','Triangle','Triángulo'],['/regions/nc-fayetteville/','Fayetteville · Sandhills','Fayetteville · Sandhills'],['/counties/','100 county guides','100 guías de condados'],['/regions/','All regions →','Todas las regiones →']]);
 badgeLink.textContent=summary.textContent=tr('Verified opening badge','Insignia de apertura verificada');
 note.textContent=tr('Choose your listing and copy the code to your site. The date shows when the source was checked.','Elige tu negocio y copia el código. La fecha indica cuándo se revisó la fuente.');
 business.setAttribute('aria-label',tr('Verified business','Negocio verificado'));code.setAttribute('aria-label',tr('Embed code','Código para insertar'));copy.textContent=tr('Copy code','Copiar código');
 if(partner){partner.querySelector('h2').textContent=tr('Sponsor a local guide','Patrocina una guía local');partner.querySelector('.nn-partner-kicker').textContent=tr('SPONSORSHIP','PATROCINIO')}
 paint();
}
filter.onchange=paint;
for(const event of ['nextnearby-town','pageshow','storage'])window.addEventListener(event,paint);
new MutationObserver(language).observe(document.documentElement,{attributes:true,attributeFilter:['lang']});
document.body.classList.add('nn-home');
language();
fetch('/home-picks.json').then(r=>{if(!r.ok)throw Error();return r.json()}).then(rows=>{
 data=rows.filter(r=>Object.hasOwn(labels,r.status)&&/^\/(businesses\/[a-z0-9-]+\/|project\/[a-f0-9]{32}\/|search\/#project=[a-f0-9]{32})$/.test(r.url)&&(!r.source||/^https:\/\//.test(r.source)));
 filter.add(new Option(tr('All towns','Todos los municipios'),''));
 for(const t of [...new Set(data.map(r=>r.town))].sort())filter.add(new Option(t,t));
 for(const r of data.filter(r=>r.source).sort((a,b)=>a.name.localeCompare(b.name)))business.add(new Option(r.name+' · '+r.town,r.url));
 state='ready';embed();
}).catch(()=>{state='failed'}).finally(()=>{
 for(const e of [business,code,image,copy])e.hidden=!business.value;
 if(!business.value)msg.textContent=tr('No badge available.','No hay insignias disponibles.');
 paint();
});
})();
