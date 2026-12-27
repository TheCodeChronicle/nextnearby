import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {pathToFileURL} from 'node:url';

const esc=value=>String(value).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const title=s=>s[0].toUpperCase()+s.slice(1);
const categories={business:'Negocios',commercial:'Comercio',industrial:'Industria',residential:'Vivienda',infrastructure:'Infraestructura'};
const label=(en,es)=>'<span lang="en">'+esc(en)+'</span><span lang="es">'+esc(es)+'</span>';
const path='/county-leads/wilson/';
const link=(url,text)=>'<a href="'+esc(url)+'" rel="noopener noreferrer">'+text+'</a>';
const sourceKeys=['summary','category','status','discrepancies','evidence_basis','evidence_confidence'];

export function validate(data){
 const rows=Object.entries(data.projects);
 if(!rows.length)throw Error('Empty Wilson research feed');
 for(const [id,r] of rows){
  if(!/^wilson:[a-z0-9-]+$/.test(id)||id!==r.key||r.manual_review!==true||r.status==='Closed'||!['high','medium'].includes(r.evidence_confidence)
     ||!Object.hasOwn(categories,r.category)||!r.es?.description||!r.es.status_es||r.es.discrepancies.length!==r.discrepancies.length
     ||JSON.stringify(r.translation_source)!==JSON.stringify(sourceKeys.map(k=>r[k]))||!r.description.startsWith(r.summary))
   throw Error('Review publication and translation for '+id);
  for(const url of [r.link,...r.supporting_source_urls]){
   const u=new URL(url);
   if(u.protocol!=='https:'||u.username||u.password)throw Error('Invalid Wilson citation '+id);
  }
 }
 return rows.map(([,r])=>r);
}
function card(r,duplicate){
 const ref=r.key.slice(7);
 const notes=r.discrepancies.map((n,i)=>'<li>'+label(n,r.es.discrepancies[i])+'</li>').join('');
 const sources=[r.link,...r.supporting_source_urls].map((url,i)=>link(url,label(i?'Additional source':'Source',i?'Fuente adicional':'Fuente')+' · '+esc(new URL(url).hostname))).join('<br>');
 return `<article id="${ref}" data-lead="${r.key}" data-group="${r.category}" data-place="${esc(r.municipality||'county')}" data-stage="${esc(r.status)}">
 <p class="eyebrow">${label(title(r.category),r.es.category_es)}</p>
 <h2>${esc(r.name)}</h2>
 <p>${r.municipality?esc(r.municipality):label('Municipality not assigned','Sin municipio asignado')}${r.street_address?' · '+esc(r.street_address):''}</p>
 <strong>${label(r.status,r.es.status_es)}</strong>
 <p>${label(r.summary,r.es.description)}</p>
 ${duplicate?'<p>'+link('#'+duplicate.slice(7),label('Possible duplicate — compare record','Posible duplicado · Comparar registros'))+'</p>':''}
 ${notes?'<ul>'+notes+'</ul>':''}
 <details><summary>${label('Evidence and sources','Documentación y fuentes')}</summary>
 <p>${label('Confidence: '+r.evidence_confidence,'Confianza: '+r.es.evidence_confidence_es)} · ${label(r.evidence_basis.replaceAll('_',' '),r.es.evidence_basis_es)}</p>
 ${sources}</details><button type="button" data-save aria-pressed="false" hidden>${label('Save lead','Guardar referencia')}</button></article>`;
}

export function publishWilson(){
 const data=JSON.parse(readFileSync('data/county-leads/wilson.json'));
 const rows=validate(data);
 const duplicates=new Map(data.duplicates.flatMap(([a,b])=>[[a,b],[b,a]]));
 const cards=rows.map(r=>card(r,duplicates.get(r.key))).join('\n');
 const choose=(id,en,es,choices)=>`<label>${label(en,es)}<select id="${id}"><option value="" data-es="Todas las opciones">All</option>${[...choices].map(([value,a,b])=>'<option value="'+esc(value)+'" data-es="'+esc(b)+'">'+esc(a)+'</option>').join('')}</select></label>`;
 const locations=[...new Set(rows.map(r=>r.municipality).filter(Boolean))].sort().map(x=>[x,x,x]);
 locations.push(['county','Municipality not assigned','Sin municipio asignado']);
 const statuses=new Map(rows.map(r=>[r.status,[r.status,r.status,r.es.status_es]]));
 const heading=['Wilson County research leads','Proyectos por verificar en el condado de Wilson'];
 for(const [prefix,lang] of [['','en'],['/es','es']]){
  const dir='docs'+prefix+path;
  mkdirSync(dir,{recursive:true});
  const html=`<!doctype html><html lang="${lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
 <meta name="robots" content="noindex,follow"><title>${heading[lang==='es'?1:0]} | NextNearby</title>
 <link rel="stylesheet" href="/premium.css"><link rel="stylesheet" href="/premium-explore.css">
 <style>
 html[lang=en] #wilson [lang=es],html[lang=es] #wilson [lang=en],#wilson [hidden]{display:none!important}
 #wilson{overflow-wrap:anywhere}#wilson article{border:1px solid #8795a659;border-radius:18px;padding:18px;scroll-margin-top:90px}
 #wilson .leads,#wilson .filters{display:grid;gap:16px;grid-template-columns:repeat(auto-fit,minmax(min(100%,310px),1fr));align-items:start}
 #wilson :is(select,input:not([type=checkbox]),button){box-sizing:border-box;max-width:100%;padding:10px;border:1px solid #82949f;border-radius:12px;min-height:44px;font:inherit;background:transparent;color:inherit}
 #wilson :is(input:not([type=checkbox]),select){display:block;width:100%;margin:5px 0}#wilson option{background:Canvas;color:CanvasText}
 #wilson summary,#wilson button{cursor:pointer;padding-block:12px}#wilson button[aria-pressed=true]{background:#11665c;color:white}
 </style></head><body class="premium-explore"><div class="premium-shell"><header class="premium-header"><a class="wordmark" href="/">Next<span>Nearby</span>.</a><button id="appearance" type="button">System</button></header><main>
 <nav aria-label="Home"><a href="/">Home</a></nav>
 <div id="wilson" translate="no">
 <a href="/counties/wilson/">${label('Wilson County directory','Directorio del condado de Wilson')}</a>
 <section class="hero"><p class="eyebrow">${label('RESEARCH · '+data.checked,'INVESTIGACIÓN · '+data.checked)}</p><h1>${label(...heading)}</h1>
 <p>${label('These reports await independent verification. A reported opening does not confirm current operations. Some reports may refer to the same project.','Estos informes requieren verificación independiente. Una apertura reportada no confirma que el negocio siga en funcionamiento. Puede haber varios informes sobre el mismo proyecto.')}</p></section>
 <div id="lead-controls" hidden><label>${label('Search names, addresses or projects','Buscar nombres, direcciones o proyectos')}<input id="lead-query" type="search"></label>
 <div class="filters">${choose('group','Category','Categoría',Object.entries(categories).map(([k,v])=>[k,title(k),v]))}
 ${choose('place','Municipality','Municipio',locations)}
 ${choose('stage','Reported status','Estado reportado',statuses.values())}</div>
 <label><input type="checkbox" id="saved-leads"> ${label('Saved leads only','Solo referencias guardadas')}</label>
 <button type="button" id="reset-leads">${label('Reset filters','Borrar filtros')}</button>
 <p id="lead-count" role="status"></p><p id="lead-feedback" role="status"></p></div>
 <div class="leads">${cards}</div></div></main></div>
 <script defer src="/wilson-leads.js"></script></body></html>`;
  writeFileSync(dir+'index.html',html.replace(/[ \t]+$/gm,''));
 }
}

export function connectWilson(){
 const insert=(file,marker,html)=>{
  const text=readFileSync(file,'utf8');
  if(text.includes('county-leads/wilson/'))return;
  if(!text.includes(marker))throw Error('Wilson link target changed: '+file);
  writeFileSync(file,text.replace(marker,()=>marker+html));
 };
 const leads=validate(JSON.parse(readFileSync('data/county-leads/wilson.json')));
 for(const prefix of ['','/es']){
  const text=prefix?'Proyectos por verificar en el condado de Wilson':'Wilson County research leads';
  insert('docs'+prefix+'/counties/wilson/index.html','</h1>','<p><a href="'+prefix+path+'">'+text+'</a></p>');
  const county='docs'+prefix+'/counties/wilson/index.html';
  const directory=readFileSync(county,'utf8').replace(/(<article id="nc-[^"]+" data-search="([^"]+)">)([\s\S]*?)(<\/article>)/g,(all,start,name,body,end)=>{
   const place=name==='Wilson'?'City of Wilson':name;
   const count=leads.filter(r=>r.municipality===place).length;
   if(!count||body.includes('county-leads/wilson/'))return all;
   const label=prefix?'Informes por verificar':'Unverified reports';
   return start+body+'<p><a href="'+prefix+path+'?place='+encodeURIComponent(place)+'">'+label+' ('+count+')</a></p>'+end;
  });
  writeFileSync(county,directory);
 }
 const home='docs/index.html';
 writeFileSync(home,readFileSync(home,'utf8').replace('Commercial leads not assigned to individual municipalities.','Research leads by county. Verification is pending.'));
 insert(home,'<h2>More county records</h2>','<a href="'+path+'">Wilson County research leads</a>');
 insert('docs/saved/index.html','</h1>','<p><a href="'+path+'?saved=1">Saved Wilson County research leads</a></p>');
 const lookup=leads.map(r=>[r.name,r.street_address,r.municipality,r.category,r.es.category_es,r.status,r.es.status_es,r.summary,r.es.description].join(' '));
 const index='<script type="application/json" id="wilson-lookup">'+JSON.stringify(lookup).replaceAll('<','\\u003c')+'</script>';
 insert('docs/search/index.html','<main>',index+'<p id="wilson-results" hidden><a href="'+path+'">Wilson County research leads</a></p>');
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href)publishWilson();
