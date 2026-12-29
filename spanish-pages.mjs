import {existsSync,readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {formatSpanish} from './locale-patterns.mjs';
import {ui,stages} from './bilingual.mjs';

export function publishSpanish({base,urls,esc,records,projects}){
 // These legacy pages acquire a complete head and navigation during theme installation.
 for(const [slug,description] of [
  ['privacy','Manage optional analytics and learn how NextNearby handles privacy preferences, local storage and public records.'],
  ['advertise','Explore local sponsorship options, request a free listing correction or read a NextNearby campaign report.']
 ]){
  const file='docs/'+slug+'/index.html',url=base+'/'+slug+'/';
  if(!existsSync(file))continue;
  const source=readFileSync(file,'utf8');
  if(/<meta[^>]+noindex/i.test(source))continue;
  if(!source.includes('</head>')||!source.includes('nn-language.js'))throw Error('Missing shared theme on '+slug);
  const name=source.match(/<title>(.*?)<\/title>/i)?.[1];
  if(!name)throw Error('Missing page title on '+slug);
  const graph={'@context':'https://schema.org','@type':'WebPage',name,description,url,inLanguage:'en-US'};
  let tags='';
  if(!/<link[^>]+rel="canonical"/i.test(source))tags+='<link rel="canonical" href="'+url+'">';
  if(!/<meta[^>]+name="description"/i.test(source))tags+='<meta name="description" content="'+esc(description)+'">';
  for(const [key,value] of Object.entries({title:name,description,url})){
   if(!source.includes('property="og:'+key+'"'))tags+='<meta property="og:'+key+'" content="'+esc(value)+'">';
  }
  if(!source.includes('application/ld+json'))tags+='<script type="application/ld+json">'+JSON.stringify(graph).replaceAll('<','\\u003c')+'</script>';
  if(tags)writeFileSync(file,source.replace('</head>',()=>tags+'</head>'));
  urls.add(url);
 }
 const details=new Map();
 for(const {id,label,place,state} of records){
  if(!Object.hasOwn(ui,state))continue;
  details.set('businesses/'+id,{title:label+' en '+place+', NC',name:label,description:label+' en '+place+', Carolina del Norte. Estado registrado: '+ui[state]+'. Consulta las fuentes y la fecha de revisión.'});
 }
 for(const row of projects){
  const route='project/'+row.id;
  if(!urls.has(base+'/'+route+'/')||!Object.hasOwn(stages,row.stage))continue;
  const original=Object.hasOwn(ui,row.description)||formatSpanish(row.description)?null:row.description;
  const category={homes:'Vivienda',business:'Desarrollo comercial',other:'Desarrollo municipal'}[row.group]||'Proyecto municipal';
  const summary=category+' en '+row.town+' · Estado registrado: '+stages[row.stage]+'.'+(row.date_conflict?' Las fechas publicadas son contradictorias. Consulta el documento municipal.':'');
  details.set(route,{original,summary,title:row.name+' en '+row.town+', NC',name:row.name,description:'Consulta el proyecto '+row.name+' en '+row.town+', Carolina del Norte. Estado reportado: '+stages[row.stage]+'. Consulta la documentación municipal.'});
 }
 const routes=['counties',...[...urls].map(u=>new URL(u).pathname.slice(1,-1)).filter(p=>/^counties\/[a-z-]+$/.test(p)),
  ...details.keys(),...['about','accessibility','disclaimer','editorial-standards','data-sources','terms','privacy','faq','contact','advertise'].filter(p=>urls.has(base+'/'+p+'/'))];
 const available=new Set(routes);
 for(const path of routes){
  const record=details.get(path);
  const file='docs/'+path+'/index.html', en=base+'/'+path+'/', es=base+'/es/'+path+'/';
  let source=readFileSync(file,'utf8');
  const links='<link rel="alternate" hreflang="en" href="'+en+'"><link rel="alternate" hreflang="es" href="'+es+'"><link rel="alternate" hreflang="x-default" href="'+en+'">';
  if(!source.includes('hreflang="es"')){
   source=source.replace('</head>',links+'</head>').replace(/<body\b[^>]*>/i,tag=>tag+'<noscript><a lang="es" href="'+es+'">Español</a></noscript>');
   writeFileSync(file,source);
  }
  const title=source.match(/<h1[^>]*>(.*?)<\/h1>/i)?.[1]||'';
  const label=record?.title||ui[title]||formatSpanish(title)||title;
  const description=record?.description??(path.startsWith('counties/')?'Consulta los municipios, las cifras de población y los registros disponibles del condado de '+title.replace(/ County$/,'')+', Carolina del Norte.':
   ({about:'Conoce NextNearby y su cobertura independiente de proyectos y negocios en Carolina del Norte.',
   accessibility:'Consulta las funciones de accesibilidad, las limitaciones conocidas y cómo informar de problemas.',
   disclaimer:'Consulta las limitaciones de las fechas, los estados de proyectos y los mapas de NextNearby.',
   'editorial-standards':'Conoce las normas de NextNearby sobre fuentes, correcciones y patrocinios.',
   'data-sources':'Conoce las fuentes de datos municipales y comerciales que utiliza NextNearby.',counties:'Consulta el directorio de condados y municipios de Carolina del Norte y su cobertura de proyectos.',privacy:'Consulta cómo NextNearby trata tus datos y administra las preferencias de privacidad y análisis.',terms:'Conoce los términos de uso de NextNearby y las limitaciones de los registros de proyectos.',contact:'Encuentra los canales de contacto de NextNearby para correcciones, publicidad y privacidad.',faq:'Resuelve dudas sobre los registros, la cobertura y el seguimiento de localidades en NextNearby.',advertise:'Consulta las opciones de patrocinio local y solicita una revisión de tu ficha en NextNearby.'})[path]);
  const meta=label+' | NextNearby';
  const graph={'@context':'https://schema.org','@type':path.startsWith('counties')?'CollectionPage':'WebPage',name:meta,description,url:es,inLanguage:'es-US'};
  // Resolve original relative assets before nesting a page under /es/.
  const rewrite=tag=>tag.replace(/\b(href|src)="([^"]+)"/g,(all,key,value)=>{
   if(value.startsWith('#')||value.startsWith('//')||(/^[a-z]+:/i.test(value)&&!value.startsWith(base+'/')))return all;
   const url=new URL(value,en);
   if(key==='href'&&url.pathname.endsWith('/')&&available.has(url.pathname.slice(1,-1)))url.pathname='/es'+url.pathname;
   return key+'="'+url.pathname+url.search+url.hash+'"';
  });
  const translated=text=>{
   const key=text.trim().replaceAll('&amp;','&').replaceAll('&rarr;','→').replaceAll('&rsaquo;','›').replaceAll('&rsquo;','’').replaceAll('&middot;','·').replaceAll('&#39;',"'");
   if(record&&(text.trim()===esc(record.name)||key===record.name))return text;
   const value=Object.hasOwn(ui,key)?ui[key]:Object.hasOwn(stages,key)?stages[key]:formatSpanish(key);
   if(value)return text.replace(text.trim(),()=>esc(value));
   if(key.includes(' · ')){
    const parts=key.split(' · ').map(x=>Object.hasOwn(ui,x)?ui[x]:formatSpanish(x)||x);
    if(parts.join(' · ')!==key)return text.replace(text.trim(),()=>esc(parts.join(' · ')));
   }
   return text;
  };
  let inRecordHeading=false;
  let html=source.replace(/<noscript>.*?<\/noscript>/gs,'').replace(/<title>.*?<\/title>|<meta\b[^>]*(?:name="(?:description|twitter:(?:title|description|card))"|property="og:[^"]+")[^>]*>|<link\b[^>]*rel="(?:canonical|alternate)"[^>]*>|<script type="application\/ld\+json">.*?<\/script>/gs,'')
   .replace(/<(script|style)\b[^>]*>.*?<\/\1>|<[^>]+>|[^<]+/gs,part=>{
    if(record&&/^<h1\b/i.test(part)){
     inRecordHeading=true;
     return /\btranslate=/.test(part)?part:part.replace(/^<h1/i,'<h1 translate="no"');
    }
    if(/^<\/h1>/i.test(part))inRecordHeading=false;
    if(!part.startsWith('<'))return inRecordHeading?part:translated(part);
    if(part.startsWith('<style'))return part;
    return rewrite(part).replace(/(aria-label|placeholder)="([^"]+)"/g,(_,k,v)=>k+'="'+translated(v)+'"');
   }).replace('lang="en"','lang="es"')
   .replace('</head>',()=>'<title>'+esc(meta)+'</title><meta name="description" content="'+esc(description)+'"><link rel="canonical" href="'+es+'">'+links+
    '<meta property="og:title" content="'+esc(meta)+'"><meta property="og:description" content="'+esc(description)+'"><meta property="og:url" content="'+es+'"><meta property="og:locale" content="es_US"><meta property="og:locale:alternate" content="en_US"><meta name="twitter:card" content="summary"><meta name="twitter:title" content="'+esc(meta)+'"><meta name="twitter:description" content="'+esc(description)+'"><script type="application/ld+json">'+JSON.stringify(graph).replaceAll('<','\\u003c')+'</script></head>')
   .replace(/<body\b[^>]*>/i,tag=>tag+'<noscript><a lang="en" href="'+en+'">English</a></noscript>');
  if(record?.summary){
   // Keep municipal wording in its source language, outside the generated Spanish summary.
   html=html.replace(/<p class="nn-summary">.*?<\/p>(?:<small>Case .*?<\/small>)?/s,'');
   if(record.original){
    html=html.replace(/<p data-nn-description>.*?<\/p>/s,()=>'<p lang="es">'+esc(record.summary)+'</p><details><summary>Descripción original en inglés</summary><p lang="en" translate="no">'+esc(record.original)+'</p></details>');
   }
  }
  if(record){
   html=html.replace('<p data-nn-description>','<p lang="es">').replace('<h1>','<h1 translate="no">').replace('<main>','<main><p lang="es">Se conservan los nombres, las direcciones y las fuentes originales. Algunos detalles solo están disponibles en inglés.</p>');
  }
  if(!label||!html.includes('nn-language.js'))throw Error('Missing Spanish template: '+path);
  mkdirSync('docs/es/'+path,{recursive:true});
  writeFileSync('docs/es/'+path+'/index.html',html);
  urls.add(es);
 }
 // The local directory is one click from home. Give every Spanish index
 // a direct path from it, including locations outside the featured towns.
 const directory='docs/local/index.html';
 const indexes=[...urls].map(url=>new URL(url).pathname)
  .filter(path=>path.startsWith('/es/project-index/')).sort();
 const entries=indexes.map(path=>{
  const html=readFileSync('docs'+path+'index.html','utf8');
  const label=html.match(/<h1>Proyectos de desarrollo en ([^<]+)<\/h1>/)?.[1];
  if(!label)throw Error('Missing locality heading '+path);
  return '<li><a href="'+path+'">'+label+'</a></li>';
 });
 const section='<details lang="es" translate="no"><summary>Proyectos por localidad en español</summary><ul>'+entries.join('')+'</ul></details>';
 writeFileSync(directory,readFileSync(directory,'utf8').replace('</main>',()=>section+'</main>'));
 // Keep detail paths discoverable without sending crawlers to untranslated aliases.
 for(const url of urls){
  const path=new URL(url).pathname;
  if(!path.startsWith('/es/project-index/'))continue;
  const file='docs'+path+'index.html';
  const html=readFileSync(file,'utf8').replace(/<a lang="en" href="\/(project\/[a-f0-9]+)\/"/g,(tag,route)=>available.has(route)?'<a translate="no" href="/es/'+route+'/"':tag);
  writeFileSync(file,html);
 }
}
