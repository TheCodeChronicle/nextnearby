"use strict";
(()=>{
 const {ui,stages}=/*catalog*/{};
 window.nnStageLabels=stages;
 const fold=value=>value.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();
 const keywords={
  homes:"housing vivienda viviendas casas residencial", business:"commercial negocio negocios comercio comercial",
  restaurants:"restaurants restaurante restaurantes",coffee:"coffee cafe cafeteria panaderia",grocery:"grocery supermercado abarrotes",
  retail:"retail tiendas compras",health:"healthcare salud clinica",fitness:"fitness gimnasio",entertainment:"entertainment entretenimiento",
  auto:"automotive automotriz autos",hotels:"hotels hoteles",services:"services servicios",industrial:"industrial industria oficinas"
 };
 window.nnSearchTerms={fold,keywords};
 const key="nextnearby-language";
 const native=document.documentElement.lang||'en';
 const recordPage=/^\/(?:es\/)?(?:project|businesses)\/[^/]+\/$/.test(location.pathname);
 const paired=document.querySelector('link[hreflang="es"]');
 const host=/^\/(es\/)?advertise\/$/.test(location.pathname)?document.body:document.querySelector('main')||document.body;
 const bar=document.createElement('div');
 bar.className="nn-languages";
 bar.setAttribute("role","group");
 bar.style.cssText="display:flex;flex-wrap:wrap;align-items:center;justify-content:flex-end;gap:4px;padding:6px 0;grid-column:1/-1;font:600 14px/1.4 system-ui";
 const note=document.createElement("span");
 note.style.cssText="flex:1 1 180px;font-size:13px";
 note.lang="es";
 bar.append(note);
 const save=lang=>{try{localStorage.setItem(key,lang)}catch{}};
 let pref;
 try{pref=localStorage.getItem(key)}catch{}
 let lang=native==='es'?native:pref==="es"?"es":"en";
 window.nnTranslate=text=>lang==="es"&&Object.hasOwn(ui,text)?ui[text]:text;
 const original=new WeakMap();
 const controls=[];
 /*patterns*/
 // Preserve the supplied spelling in both site and browser translation.
 const nameSelector='.nn-business-name,.nn-head strong,.nn-card .nn-head b,.nn-card h3,#watch-list h3,[data-business-name],[itemprop="name"],.nn-development-card h2,[data-search] h2,.nn-head a[href*="/businesses/"]'+(recordPage?',main h1':'');
 function preserveName(el){
  const name=el?.closest(nameSelector);
  if(!name)return false;
  if(name.getAttribute('translate')!=='no')name.setAttribute('translate','no');
  return true;
 }
 const protectedArea='.nn-languages,[translate=no],.wordmark,script,style,noscript,textarea,code,pre,[contenteditable=true],#town option:not([value=""]),#compare-a option:not([value=""]),#compare-b option:not([value=""]),.nn-development-town,.nn-town,.nn-development-card h2,[data-search] h2,.nn-business-name,.nn-head strong,.nn-card .nn-head b,.nn-card h3,#watch-list h3';
 const attributes=new WeakMap();
 const hrefs=new WeakMap();
 const canPair=/^\/(?:county-leads\/(?:wilson|wayne)|advertise|privacy|project-index\/[\w-]+|counties(?:\/[\w-]+)?|faq|terms|contact|about|accessibility|disclaimer|editorial-standards|data-sources)\/$/;
 function link(el){
  if(el.tagName!=='A'||el.hasAttribute('data-wayne-language')||el.hasAttribute('hreflang')||el.lang==='en'||!el.hasAttribute('href')||el.origin!==location.origin||el.getAttribute('href').startsWith('#'))return;
  if(!canPair.test(el.pathname)&&!hrefs.has(el))return;
  if(!hrefs.has(el))hrefs.set(el,el.getAttribute('href'));
  if(lang==='es'&&canPair.test(el.pathname))el.setAttribute('href','/es'+el.pathname+el.search+el.hash);
  else if(lang==='en'&&el.getAttribute('href')!==hrefs.get(el))el.setAttribute('href',hrefs.get(el));
 }
 function translate(n){
  const el=n.parentElement;
  if(preserveName(el))return;
  if(recordPage&&el?.closest('h1,nav[aria-label="Breadcrumb"] a:last-child,nav[aria-label="Ruta de navegación"] a:last-child'))return;
  if(el?.matches('a[href^="/businesses/"]')&&el.closest('.nn-head'))return;
  if(!el||!n.data.trim()||el.closest(protectedArea))return;
  const prior=original.get(n);
  const raw=prior?.output===n.data?prior.raw:n.data;
  if(el.hasAttribute('data-nn-description')){
   const pending=lang==='es'&&!Object.hasOwn(ui,raw.trim())&&!formatSpanish(raw.trim());
   el.lang=pending?'en':lang;
   el.classList.toggle('nn-original-en',pending);
  }
  if(lang==='en'){
   if(prior)n.data=raw;
   return;
  }
  const text=raw.trim();
  const count=el.id==="result-count"&&text.match(/^(\d+) matching records · showing (\d+)$/);
  const watch=el.matches('#watch-list article > p')&&text.match(/^(\d+) matching · (\d+) new or updated$/);
  let translation=watch?watch[1]+" coincidencias · "+watch[2]+" registros nuevos o actualizados":count?count[1]+" registros encontrados · se muestran "+count[2]:null;
  if(el.closest('.nn-town-local')){
   translation=text.replace(/^About (.+)$/,'Acerca de $1')
    .replace(/^([0-9,]+) residents/,'$1 habitantes')
    .replace(/^(\d+) recorded businesses · (\d+) listed as open$/,'$1 negocios registrados · $2 figuran como abiertos')
    .replace(/^Past target — confirm:/,'Fecha pasada por confirmar:')
    .replace(/^Reported target:/,'Fecha prevista:');
   if(translation===text)translation=null;
  }
  const stage=text.toLowerCase();
  if(!translation&&Object.hasOwn(ui,text))translation=ui[text];
  if(!translation&&Object.hasOwn(stages,stage))translation=stages[stage];
  if(!translation&&text.startsWith('Project type: ')){
   translation='Tipo de proyecto: '+text.slice(14).split(', ').map(label=>ui[label]||label).join(', ');
  }
  if(!translation&&text.startsWith('· ')&&Object.hasOwn(ui,text.slice(2)))translation='· '+ui[text.slice(2)];
  const quantity=text.match(/^(All|Proposed|Approved|Building now|Done) \((\d+)\)$/);
  if(quantity)translation=(ui[quantity[1]]||stages[quantity[1].toLowerCase()])+' ('+quantity[2]+')';
  const progress=text.match(/^(.+) — (\d+)$/);
  if(progress&&Object.hasOwn(stages,progress[1]))translation=stages[progress[1]]+' — '+progress[2];
  if(!translation&&el.closest('.changes')){
   const added=text.match(/^was added \((.+)\)$/);
   const moved=text.match(/^moved from (.+) to (.+)$/);
   const name=s=>stages[s.toLowerCase().replace(/^propsoed$/,'proposed')];
   if(added&&name(added[1]))translation='se agregó ('+name(added[1])+')';
   if(moved&&name(moved[1])&&name(moved[2]))translation='cambió de «'+name(moved[1])+'» a «'+name(moved[2])+'»';
  }
  if(!translation&&text.length<600)translation=formatSpanish(text);
  if(!translation&&text.includes(' · ')&&text.length<300){
   const parts=text.split(' · ').map(x=>Object.hasOwn(ui,x)?ui[x]:Object.hasOwn(stages,x)?stages[x]:formatSpanish(x)||x);
   if(parts.join(' · ')!==text)translation=parts.join(' · ');
  }
  if(!translation&&el.closest('[data-town-slug]')&&/^Explore .+/.test(text))translation='Explorar '+text.slice(8);
  if(!translation)return;
  if(el.tagName==='OPTION'){
   if(!el.hasAttribute('value'))el.value=el.textContent;
   el.dataset.nnOriginal=text;
  }
  const output=raw.replace(text,()=>translation);
  original.set(n,{raw,output});
  if(n.data!==output)n.data=output;
 }
 function decorate(el){
  link(el);
  if(preserveName(el))return;
  for(const key of ['aria-label','placeholder','title','alt']){
   if(!el.hasAttribute(key))continue;
   if(!attributes.has(el))attributes.set(el,{});
   const cache=attributes.get(el);
   const value=el.getAttribute(key);
   const text=cache[key]?.output===value?cache[key].text:value;
   if(!Object.hasOwn(ui,text))continue;
   const output=lang==='es'?ui[text]:text;
   cache[key]={text,output};
   if(value!==output)el.setAttribute(key,output);
  }
 }
 function render(root){
  const walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);
  while(walker.nextNode())translate(walker.currentNode);
  const fields='a[href],[placeholder],[aria-label],[title],[alt]';
  if(root.matches?.(fields))decorate(root);
  root.querySelectorAll(fields).forEach(decorate);
 }
 function apply(){
  document.documentElement.lang=lang;
  bar.setAttribute('aria-label',lang==='es'?'Idioma':'Language');
  note.textContent=lang==='es'&&native==='es'?'':lang==='es'?'Traducción parcial. El contenido sin traducir aparece en inglés.':
   !pref&&/^es\b/i.test(navigator.language)?'También disponible en español':'';
  note.hidden=!note.textContent;
  for(const b of controls){
   b.setAttribute('aria-pressed',String(b.lang===lang));
   b.style.background=b.lang===lang?'#12645c':'transparent';
   b.style.color=b.lang===lang?'white':'inherit';
  }
  render(document.body);
 }
 if(paired)host.querySelector(':scope > a[lang]')?.remove();
 for(const code of ['en','es']){
  const b=document.createElement('button');
  b.type='button';b.lang=code;b.textContent=code.toUpperCase();
  b.setAttribute('aria-label',code==='es'?'Español':'English');
  b.style.cssText='font:inherit;border:1px solid currentColor;border-radius:24px;min-width:48px;min-height:44px;padding:4px 10px;cursor:pointer';
  b.onclick=()=>{
   save(code);pref=code;
   // Translate the current form without persisting private drafts in URLs or storage.
   const editing=native==='en'&&document.querySelector('#inquiry')&&
    ['company','site','listing','change','file'].some(id=>document.getElementById(id)?.value);
   if(paired&&!editing&&code!==native&&code!==lang){
    const query=document.querySelector('#query');
    if(query)try{sessionStorage.setItem('nn-directory-switch',JSON.stringify([location.pathname.replace(/^\/es\//,'/'),query.value,document.querySelector('#county-coverage')?.value]))}catch{}
    const url=new URL(document.querySelector('link[hreflang="'+code+'"]').href);
    location.assign(url.pathname+location.search+location.hash);return;
   }
   lang=code;apply();window.dispatchEvent(new Event("nn-language-change"));
  };
  controls.push(b);bar.append(b);
 }
 const style=document.createElement('style');
 style.textContent='.nn-original-en::before{content:"Original en inglés · Traducción pendiente";display:block;font-weight:600;font-size:.85em;margin-bottom:.4em}html[lang=es] .nn-languages button{white-space:nowrap}html[lang=es] :is(.nn-development-card,.nn-directory-group,.hero){overflow-wrap:anywhere}';
 document.head.append(style);
 host.prepend(bar);
 if(paired&&document.querySelector('#query'))document.addEventListener('DOMContentLoaded',()=>{
  try{
   const [path,value,coverage]=JSON.parse(sessionStorage.getItem('nn-directory-switch')||'[]');
   sessionStorage.removeItem('nn-directory-switch');
   if(path!==location.pathname.replace(/^\/es\//,'/'))return;
   const query=document.querySelector('#query');
   query.value=value;
   if(coverage)document.querySelector('#county-coverage').value=coverage;
   query.dispatchEvent(new Event('input'));
  }catch{}
 });
 apply();
 new MutationObserver(changes=>{
  if(lang!=='es')return;
  for(const change of changes){
   if(change.type==='characterData')translate(change.target);
   for(const n of change.addedNodes)if(n.nodeType===1)render(n);else if(n.nodeType===3)translate(n);
  }
 }).observe(document.body,{childList:true,subtree:true,characterData:true});
})();
