import {hosting} from '../hosting-config.mjs';
const site=hosting().publicOrigin;
let pending,cache,expires=0;
async function registry(){
 if(Date.now()<expires)return cache;
 if(!pending)pending=(async()=>{
  const r=await fetch(site+'/business-verification/registry.json',{redirect:'error',signal:AbortSignal.timeout(6000)});
  if(!r.ok)throw Error('Registry unavailable');
  const {businesses}=await r.json();
  if(!Array.isArray(businesses)||!businesses.length)throw Error('Empty registry');
  cache=new Map(businesses.map(b=>[b.id,b]));
  expires=Date.now()+120000;
  return cache;
 })().finally(()=>{pending=null});
 return pending;
}
export function badgeData(b,now=Date.now()){
 const age=(now-Date.parse(b.verified+'T00:00:00Z'))/86400000;
 const current=b.status==='open'&&!b.review_due&&age>=0&&age<91;
 return {id:b.id,name:b.name,town:b.town,location:b.location||'',checked:b.verified,reportedOpen:current,
  label:current?'Reported open':b.status==='open'?'Review due':'Open status unconfirmed',url:site+'/businesses/'+b.id+'/'};
}
const xml=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
export function badgeSvg(b){
 const title=xml(b.name+' · '+b.town+' · '+b.location);
 return `<svg xmlns="http://www.w3.org/2000/svg" width="320" height="86" viewBox="0 0 320 86" role="img"><title>${title} · ${xml(b.label)}</title><rect width="320" height="86" rx="12" fill="#102c34"/><g font-family="system-ui,sans-serif" fill="white"><text x="14" y="23" font-size="13">${xml((b.name+' · '+b.town).slice(0,38))}</text><text x="14" y="49" font-weight="bold" font-size="18" fill="${b.reportedOpen?'#85edd0':'#ffdb99'}">${xml(b.label)}</text><text x="14" y="72" font-size="12">NextNearby · Source checked ${xml(b.checked)}</text></g></svg>`;
}
export async function serveBadge(req,res,end){
 const m=req.url.match(/^\/badge\/([a-z0-9-]{1,120})\.(svg|json)$/);
 if(!m||!['GET','HEAD'].includes(req.method))return end(404);
 try{
  const row=(await registry()).get(m[1]);
  if(!row)return end(404);
  const b=badgeData(row),svg=m[2]==='svg';
  res.setHeader('Content-Type',svg?'image/svg+xml; charset=utf-8':'application/json');
  res.setHeader('Cross-Origin-Resource-Policy','cross-origin');
  res.setHeader('Cache-Control','public, max-age=120, must-revalidate');
  res.setHeader('Content-Security-Policy',"default-src 'none'; sandbox");
  return end(200,req.method==='HEAD'?'':svg?badgeSvg(b):JSON.stringify(b));
 }catch{return end(503)}
}
