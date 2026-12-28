// Inspect actual head tags, ignoring comments and script/style raw text.
export function headTags(html, tag){
 const head=html.match(/<head\b[^>]*>([\s\S]*?)<\/head\s*>/i)?.[1]||'';
 const cleaned=head.replace(/<!--[\s\S]*?-->|<(script|style)\b[^>]*>[\s\S]*?<\/\1\s*>/gi,'');
 const pattern=new RegExp('<'+tag+'\\b((?:"[^"]*"|\'[^\']*\'|[^\'">])*)>','gi');
 return [...cleaned.matchAll(pattern)].map(m=>{
  const attrs=Object.create(null);
  for(const a of m[1].matchAll(/([^\s=/"'<>]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+)))?/g)){
   const key=a[1].toLowerCase();
   if(!Object.hasOwn(attrs,key))attrs[key]=a[2]??a[3]??a[4]??'';
  }
  return attrs;
 });
}
export const metaTags=(html,key,value)=>headTags(html,'meta').filter(a=>a[key]?.trim().toLowerCase()===value);
export const canonicals=html=>headTags(html,'link').filter(a=>a.rel?.toLowerCase().split(/\s+/).includes('canonical'));
export const isNoindex=html=>headTags(html,'meta').some(a=>['robots','googlebot'].includes(a.name?.trim().toLowerCase())&&/(?:^|[\s,])(?:noindex|none)(?:$|[\s,])/i.test(a.content||''));

// Supplementary pages stay outside the sitemap. Respect intentional exclusions and aliases.
export function supplementalHead(html,href){
 if(isNoindex(html)||canonicals(html).length)return html;
 if(!/^https:\/\/[a-z0-9.-]+\/[a-z0-9/-]*\/$/.test(href))throw Error('Invalid supplementary URL');
 return html.replace(/<\/head\s*>/i,'<link rel="canonical" href="'+href+'"></head>');
}
export function validatePreferred(html,href){
 const tags=canonicals(html);
 if(tags.length!==1||tags[0].href!==href||isNoindex(html))throw Error('Invalid preferred URL '+href);
}

/** Record previews are generated at build time for social crawlers. */
export function recordSocial({name,town,stage,summary,checked,url,image}){
 const esc=v=>String(v).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
 const clean=v=>String(v||'').replace(/\s+/g,' ').trim();
 const state=clean(stage)||'Status recorded';
 const place=clean(town);
 const subject=clean(name);
 const title=subject+' ('+place+', NC) — '+state+' | NextNearby';
 const date=/^\d{4}-\d{2}-\d{2}$/.test(checked||'')?checked:null;
 const body=clean(summary)||'Read the original public record for details.';
 const description=body+(date?' Source checked '+date+'.':' Source-check date unavailable.');
 const socialTitle=state+': '+subject+' in '+place+', NC';
 const socialDescription=body+(date?' (Source checked '+date+')':' (Source-check date unavailable)');
 for(const u of [url,image]){const parsed=new URL(u);if(parsed.protocol!=='https:'||parsed.username||parsed.password)throw Error('Invalid social URL')}
 const meta=(key,k,v)=>'<meta '+key+'="'+k+'" content="'+esc(v)+'">';
 const tags=meta('property','og:type','article')+meta('property','og:site_name','NextNearby')+meta('property','og:title',socialTitle)+meta('property','og:description',socialDescription)+meta('property','og:url',url)+meta('property','og:image',image)+meta('name','twitter:card','summary_large_image')+meta('name','twitter:title',socialTitle)+meta('name','twitter:description',socialDescription)+meta('name','twitter:image',image);
 return {title,description,tags};
}
