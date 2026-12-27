import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
const esc=v=>String(v).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const pair=(en,es)=>'<span lang="en">'+esc(en)+'</span><span lang="es">'+esc(es)+'</span>';
const categories={industrial:['Industrial','Industria'],commercial:['Commercial','Comercio'],residential:['Residential','Vivienda'],business:['Business','Negocios']};
const route='/county-leads/wayne/';
const heading=['Wayne County research leads','Proyectos por verificar en el condado de Wayne'];
export function validateWayne(data){
 if(data.confirmed_openings!==false||!Array.isArray(data.records)||!data.records.length)throw Error('Invalid Wayne review boundary');
 const ids=new Set();
 for(const r of data.records){
  if(!/^[a-z0-9-]+$/.test(r.id)||ids.has(r.id)||r.manual_review!==true||!Object.hasOwn(categories,r.category)||!r.name||!r.place)throw Error('Invalid Wayne record');
  ids.add(r.id);
  for(const field of ['status','description'])if(!Array.isArray(r[field])||r[field].length!==2||r[field].some(x=>typeof x!=='string'||!x.trim()))throw Error('Missing bilingual fields');
  if(!r.sources?.length)throw Error('Missing sources');
  for(const source of r.sources){const u=new URL(source);if(u.protocol!=='https:'||u.username||u.password)throw Error('Unsafe source');}
 }
 return data.records;
}
export function publishWayne(){
 const data=JSON.parse(readFileSync('data/county-leads/wayne-public.json','utf8')),rows=validateWayne(data);
 for(const [prefix,lang] of [['','en'],['/es','es']]){
 const dir='docs'+prefix+route;mkdirSync(dir,{recursive:true});
 const cards=rows.map(r=>'<article data-wayne-lead data-category="'+esc(r.category)+'" data-place="'+esc(r.place)+'"><p>'+pair(...categories[r.category])+'</p><h2 translate="no">'+esc(r.name)+'</h2><p>'+esc(r.place)+'</p><strong>'+pair(...r.status)+'</strong><p>'+pair(...r.description)+'</p><details><summary>'+pair('Evidence and sources','Documentación y fuentes')+'</summary><p>'+pair('Reviewed','Revisado')+' '+esc(r.checked||data.checked)+'</p><ul>'+r.sources.map(s=>'<li><a href="'+esc(s)+'" rel="noopener noreferrer">'+esc(new URL(s).hostname)+'</a></li>').join('')+'</ul></details></article>').join('');
 const filter='<label>'+pair('Category','Categoría')+'<select id="wayne-category"><option value="">'+(lang==='es'?'Todas':'All')+'</option>'+Object.entries(categories).map(([k,v])=>'<option value="'+k+'">'+esc(v[lang==='es'?1:0])+'</option>').join('')+'</select></label>';
 const html='<!doctype html><html lang="'+lang+'"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,follow"><title>'+esc(heading[lang==='es'?1:0])+' | NextNearby</title><link rel="stylesheet" href="/premium.css"><link rel="stylesheet" href="/premium-explore.css"><style>html[lang=en] #wayne [lang=es],html[lang=es] #wayne [lang=en],#wayne [hidden]{display:none!important}#wayne{overflow-wrap:anywhere}#wayne article{border:1px solid #8795a659;border-radius:18px;padding:18px}#wayne .leads{display:grid;gap:16px;grid-template-columns:repeat(auto-fit,minmax(min(100%,310px),1fr))}#wayne input,#wayne select{display:block;width:100%;max-width:100%;box-sizing:border-box;padding:10px;margin:8px 0;font:inherit;color:inherit;background:Canvas;border:1px solid #82949f;border-radius:8px}</style></head><body class="premium-explore"><div class="premium-shell"><header class="premium-header"><a class="wordmark" href="/">Next<span>Nearby</span>.</a><button id="appearance" type="button">System</button></header><main><nav><a href="/" data-wayne-home>'+(lang==='es'?'Inicio':'Home')+'</a></nav><div id="wayne" translate="no"><nav aria-label="'+(lang==='es'?'Idioma':'Language')+'" data-wayne-nav><a href="/county-leads/wayne/" data-wayne-language="en">English</a> · <a href="/es/county-leads/wayne/" data-wayne-language="es">Español</a></nav><p><a href="'+prefix+'/counties/wayne/">'+pair('Wayne County directory','Directorio del condado de Wayne')+'</a></p><section class="hero"><h1>'+pair(...heading)+'</h1><p>'+pair('Research reports only. Current operations, completion and opening dates are not confirmed.','Solo informes de investigación. No se confirman las operaciones actuales, la finalización ni las fechas de apertura.')+'</p><p>'+pair('Review dates vary by source.','Las fechas de revisión varían según la fuente.')+'</p></section><div id="wayne-controls" hidden><label>'+pair('Search developments','Buscar proyectos')+'<input id="wayne-query" type="search"></label>'+filter+'<p id="wayne-count" role="status"></p></div><div class="leads">'+cards+'</div></div></main></div><script defer src="/wayne-leads.js"></script></body></html>';
 // Both explicit language links must remain visible.
 writeFileSync(dir+'index.html',html);
 }
}
export function connectWayne(){
 for(const prefix of ['','/es']){
  const file='docs'+prefix+'/counties/wayne/index.html',html=readFileSync(file,'utf8');
  if(html.includes(route))continue;
  if(!html.includes('</h1>'))throw Error('Wayne directory heading missing');
  writeFileSync(file,html.replace('</h1>','</h1><p><a href="'+prefix+route+'">'+heading[prefix?1:0]+'</a></p>'));
 }
}
