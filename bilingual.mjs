import {formatSpanish} from './locale-patterns.mjs';
import {readFileSync,writeFileSync} from 'node:fs';
export const stages=JSON.parse(readFileSync('es-stages.json'));
export const ui=JSON.parse(readFileSync('es-ui.json'));

export function installLanguages(){
 const profiles=JSON.parse(readFileSync('town-identity.json')).towns;
 for(const row of Object.values(profiles)){
  for(const field of ['history','editorialTagline']){
   if(!row[field]||!row[field+'Es'])throw new Error('Incomplete town profile: '+row.editorialTagline);
   ui[row[field]]=row[field+'Es'];
  }
 }
 const source=readFileSync('language.js','utf8');
 writeFileSync('docs/nn-language.js',source.replace('/*patterns*/',()=>formatSpanish.toString()).replace('/*catalog*/{}',()=>JSON.stringify({ui,stages})));
}

export function spanishIndex({route,label,rows,page,base,esc,validSource}){
 const es='es/'+route;
 const enUrl=base+'/'+route+'/',esUrl=base+'/'+es+'/';
 const title='Proyectos de desarrollo en '+label;
 const cards=rows.map(r=>{
  const status=Object.hasOwn(stages,r.stage)?esc(stages[r.stage]):'<span lang="en">'+esc(r.stage)+'</span> (sin traducir)';
  const group={homes:'Vivienda',business:'Comercio',other:'Otros proyectos'}[r.group]||'Proyecto';
  const source=validSource(r.record_source)?'<a href="'+esc(r.record_source)+'" rel="noopener noreferrer">Consultar la fuente original</a>':'';
  return '<article class="nn-development-card"><p class="nn-development-kind">'+group+'</p><h2><a lang="en" href="/project/'+esc(r.id)+'/">'+esc(r.name)+'</a></h2><p class="nn-development-status">Estado del proyecto: '+status+'</p>'+source+'</article>';
 }).join('');
 page(es,title+', NC | NextNearby',(rows.length===1?'Consulta el registro del proyecto en ':'Consulta '+rows.length+' registros de proyectos en ')+label+', Carolina del Norte, con las etapas reportadas y enlaces a las fuentes originales.',
  '<section class="hero"><h1>'+esc(title)+'</h1><p>Consulta la etapa de cada proyecto según los registros municipales. Los detalles se muestran en inglés. Un registro no garantiza una apertura.</p></section><div class="grid nn-development-grid">'+cards+'</div>',
  [['Inicio',base+'/'],[label,esUrl]]);
 const links='<link rel="alternate" hreflang="en" href="'+enUrl+'"><link rel="alternate" hreflang="es" href="'+esUrl+'"><link rel="alternate" hreflang="x-default" href="'+enUrl+'">';
 for(const [path,spanish] of [[route,false],[es,true]]){
  const file='docs/'+path+'/index.html';
  let html=readFileSync(file,'utf8').replace('</head>',links+'</head>');
  const switcher=spanish?'<a lang="en" href="'+enUrl+'">English</a>':'<a lang="es" href="'+esUrl+'">Español</a>';
  html=html.replace('<main>','<main>'+switcher);
  if(spanish)html=html.replace('lang="en"','lang="es"').replace('content="en_US"','content="es_US"')
   .replace('"inLanguage":"en-US"','"inLanguage":"es-US"').replace('aria-label="Breadcrumb"','aria-label="Ruta de navegación"')
   .replace(/<footer>.*?<\/footer>/s,'<footer><a href="/">Inicio</a> · <a href="/search/">Buscar proyectos</a><p>Los registros públicos pueden estar incompletos.</p></footer>')
   .replace('</head>','<script defer src="/traffic.js" referrerpolicy="no-referrer"></script></head>');
  writeFileSync(file,html);
 }
}
