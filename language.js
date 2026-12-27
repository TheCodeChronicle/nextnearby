"use strict";
(()=>{
 const {ui,stages}=/*catalog*/{};
 window.nnStageLabels=stages;
 const key="nextnearby-language";
 const native=document.documentElement.lang;
 const paired=document.querySelector('link[hreflang="es"]');
 const host=document.querySelector('main')||document.body;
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
 let lang=paired?native:pref==="es"?"es":"en";
 window.nnTranslate=text=>lang==="es"&&Object.hasOwn(ui,text)?ui[text]:text;
 const original=new WeakMap();
 const controls=[];
 const info=/^\/(faq|contact|advertise)\//.test(location.pathname);
 const selector=(info?'main :is(p,h1,h2,a,li,summary),':'')+
  (location.pathname==='/advertise/'?'h1,h2,.cta,':'')+
  (document.querySelector('#project-query')?'h1,.hero p,p.muted,':'')+
  (document.querySelector('#global-query')?'.hero h1,.hero p,':'')+
  '#watch-note,#watch-list article > p,#watch-list > p,#result-count,.nn-more-dialog :is(a,h2),.location-line a,.hero :is(a,span),#community-feed :is(h2,p,button),#browse-categories :is(a,span,p),#explore-directory :is(h3,strong,small,a),.section-head a,footer p,nav a,nav button,footer a,footer strong,.premium-header button,.nn-header-advertise,label,button,summary,option[value],.nn-development-status,.nn-development-kind,.nn-development-cta,.section-head h2,.quick-grid a,.quick-grid span';
 function translate(el){
  if(el.closest('.nn-languages,[translate=no],#town,#compare-a,#compare-b,.wordmark,[data-town-slug]'))return;
  const dict=el.matches('.nn-development-status,#stage-filter option')?stages:ui;
  for(const n of el.childNodes){
   if(n.nodeType!==3)continue;
   const prior=original.get(n);
   const raw=prior?.output===n.data?prior.raw:n.data;
   const text=raw.trim();
   const count=el.id==="result-count"&&text.match(/^(\d+) matching records · showing (\d+)$/);
   const watch=el.matches('#watch-list article > p')&&text.match(/^(\d+) matching · (\d+) new or updated$/);
   if(!text||(!watch&&!count&&!Object.hasOwn(dict,text)))continue;
   const translation=watch?watch[1]+" coincidencias · "+watch[2]+" registros nuevos o actualizados":count?count[1]+" registros encontrados · se muestran "+count[2]:dict[text];
   const output=lang==="es"?raw.replace(text,translation):raw;
   original.set(n,{raw,output});
   if(n.data!==output)n.data=output;
  }
 }
 function render(root){
  if(root.matches?.(selector))translate(root);
  root.querySelectorAll(selector).forEach(translate);
  for(const el of root.querySelectorAll('input[placeholder],nav[aria-label]')){
   const attr=el.matches('input')?'placeholder':'aria-label';
   if(!original.has(el))original.set(el,el.getAttribute(attr));
   const text=original.get(el);
   if(Object.hasOwn(ui,text))el.setAttribute(attr,lang==='es'?ui[text]:text);
  }
 }
 function apply(){
  document.documentElement.lang=lang;
  bar.setAttribute('aria-label',lang==='es'?'Idioma':'Language');
  note.textContent=lang==='es'?'Traducción parcial. El contenido sin traducir aparece en inglés.':
   !pref&&/^es\b/i.test(navigator.language)?'También disponible en español':'';
  note.hidden=!note.textContent;
  for(const b of controls){
   b.setAttribute('aria-pressed',String(b.lang===lang));
   b.style.background=b.lang===lang?'#12645c':'transparent';
   b.style.color=b.lang===lang?'white':'inherit';
  }
  render(document);
 }
 if(paired)host.querySelector(':scope > a[lang]')?.remove();
 for(const code of ['en','es']){
  const b=document.createElement('button');
  b.type='button';b.lang=code;b.textContent=code.toUpperCase();
  b.setAttribute('aria-label',code==='es'?'Español':'English');
  b.style.cssText='font:inherit;border:1px solid currentColor;border-radius:24px;min-width:48px;min-height:44px;padding:4px 10px;cursor:pointer';
  b.onclick=()=>{
   save(code);pref=code;
   if(paired&&code!==native){
    const url=new URL(document.querySelector('link[hreflang="'+code+'"]').href);
    location.assign(url.pathname+location.search+location.hash);return;
   }
   lang=code;apply();window.dispatchEvent(new Event("nn-language-change"));
  };
  controls.push(b);bar.append(b);
 }
 host.prepend(bar);
 apply();
 new MutationObserver(changes=>{
  if(lang!=='es')return;
  for(const change of changes){
   if(change.target.matches?.(selector))translate(change.target);
   for(const n of change.addedNodes)if(n.nodeType===1)render(n);
  }
 }).observe(document.body,{childList:true,subtree:true});
})();
