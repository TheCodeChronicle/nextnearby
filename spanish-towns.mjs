import {mkdirSync, readFileSync, writeFileSync} from 'node:fs';
import {formatSpanish} from './locale-patterns.mjs';
import {ui} from './bilingual.mjs';

export function publishTownPairs({base,urls,esc,towns,townIdentity}){
 for(const [slug,name] of Object.entries(towns)){
  const row=townIdentity[slug], en=base+'/'+slug+'/', es=base+'/es/'+slug+'/';
  const file='docs/'+slug+'/index.html';
  const source=readFileSync(file,'utf8').replace(/<!-- town-pair -->.*?<!-- end-pair -->/gs,'');
  if(!urls.has(en)||!row?.historyEs||!row.editorialTaglineEs||!source.includes('nn-town-story'))
   throw Error('Incomplete guide '+slug);
  const tags=[['en',en],['es',es],['x-default',en]].map(([lang,url])=>
   '<link rel="alternate" hreflang="'+lang+'" href="'+url+'">').join('');
  const paired=source.replace('</head>','<!-- town-pair -->'+tags+'<!-- end-pair --></head>');
  const switcher=(lang,url,label)=>'<!-- town-pair --><noscript><a lang="'+lang+'" href="'+url+'">'+label+'</a></noscript><!-- end-pair -->';
  writeFileSync(file,paired.replace('</h1>','</h1>'+switcher('es',es,'Español')));
  const title='Negocios y proyectos en '+name+', NC | NextNearby';
  const description='Conoce la historia de '+name+', Carolina del Norte. Consulta proyectos locales, comercios y fechas previstas de apertura con sus fuentes.';
  const html=paired.replace('<html lang="en"','<html lang="es"')
   .replace(/<title>.*?<\/title>/s,()=>'<title>'+esc(title)+'</title>')
   .replace(/<link rel="canonical"[^>]*>/,'<link rel="canonical" href="'+es+'">')
   .replace(/<meta (name|property)="(description|og:description|og:title|og:url)"[^>]*>/g,
    (_,attr,key)=>'<meta '+attr+'="'+key+'" content="'+esc(key==='og:url'?es:key==='og:title'?title:description)+'">')
   .replace('</head>','<meta property="og:locale" content="es_US"></head>')
   .replace(/<script type="application\/ld\+json">(.*?)<\/script>/gs,(tag,json)=>{
    const graph=JSON.parse(json);
    if(graph.url!==en)return tag;
    Object.assign(graph,{url:es,name:title,description,inLanguage:'es-US'});
    return '<script type="application/ld+json">'+JSON.stringify(graph).replaceAll('<','\\u003c')+'</script>';
   })
   .replace(/<h1([^>]*)>.*?<\/h1>/s,(_,attrs)=>'<h1'+attrs+'>Novedades en '+esc(name)+'</h1>'+switcher('en',en,'English'))
   .replace(/<p class="kicker">[^<]*<\/p>/,()=>'<p class="kicker">'+esc(name)+', Carolina del Norte · Proyectos locales</p>')
   .replace(/<(script|style)\b[^>]*>.*?<\/\1>|<[^>]+>/gs,tag=>
    tag.replace(/^([^>]* )(src|href)="\.\.\//,'$1$2="/'))
   .replace(/(<(?:span|h2|summary|small|button|label|option|p|a)\b[^>]*>)([^<>]+)(?=<\/)/g,(part,opening,text)=>{
    const key=text.trim().replaceAll('&amp;','&').replaceAll('&#39;',"'").replaceAll('&rsquo;','’');
    const story=key===row.history||key===row.editorialTagline;
    const control=/^<(?:h2|summary|button|label|option)\b/.test(opening);
    const shared=/^(Regional landmark|Historic site|Nearby landmark|Town water system|Board meeting minutes|Parks and recreation|Town charter records|Meetings and agendas|Public reference pages for manual review|The story behind|An original NextNearby|Explore local history|Official town website|No associated centers|No qualifying opening announcements)/.test(key);
    if(!story&&!control&&!shared)return part;
    const label=Object.hasOwn(ui,key)?ui[key]:formatSpanish(key);
    return label?opening+esc(label):part;
   });
  if(!html.includes(esc(row.historyEs))||!html.includes(esc(row.editorialTaglineEs)))throw Error('Missing Spanish story '+slug);
  mkdirSync('docs/es/'+slug,{recursive:true});
  writeFileSync('docs/es/'+slug+'/index.html',html);
  urls.add(es);
 }
}
