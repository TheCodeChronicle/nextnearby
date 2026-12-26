// Advisory signals only: not Google's criteria or a reason to remove pages.
export function contentSignal(html){
 const body=html.match(/<main\b[^>]*>([\s\S]*?)<\/main\s*>/i)?.[1];
 if(!body)return null;
 const text=body.replace(/<!--[\s\S]*?-->|<(script|style|nav|svg|noscript)\b[^>]*>[\s\S]*?<\/\1\s*>/gi,' ').replace(/<[^>]+>/g,' ').replace(/&(?:#\d+|#x[0-9a-f]+|[a-z]+);/gi,' ').toLowerCase().replace(/[^\p{L}\p{N}]+/gu,' ').trim();
 if(!text)return {words:0,key:''};
 return {words:text.split(/\s+/).length,key:text};
}
export function contentReview(rows){
 const shortMain=[],duplicateMain=[],groups=new Map();
 for(const {route,html} of rows){
  const s=contentSignal(html);if(!s)continue;
  if(s.words<100)shortMain.push({route,words:s.words});
  if(s.key){if(!groups.has(s.key))groups.set(s.key,[]);groups.get(s.key).push(route);}
 }
 for(const routes of groups.values())if(routes.length>1)duplicateMain.push({routes});
 return {shortMain,duplicateMain};
}
