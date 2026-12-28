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
