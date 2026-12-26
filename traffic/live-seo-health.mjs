// Fixed public URLs only; no owner credentials or visitor identifiers.
const origin='https://nextnearby.onrender.com';
const routes=['/','/robots.txt','/sitemap.xml','/clayton/','/fuquay-varina/','/businesses/','/local/'];
export async function probeSite(request=fetch,now=Date.now){
 const checked=new Date(now()).toISOString();
 const pages=await Promise.all(routes.map(async path=>{
  const start=now();
  try{
   const r=await request(origin+path,{redirect:'manual',signal:AbortSignal.timeout(8000)});
   const responseMs=Math.max(0,now()-start);
   const type=r.headers.get('content-type')||'';
   const contentLength=r.headers.get('content-length');
   const bytes=contentLength!==null&&/^\d+$/.test(contentLength)?Number(contentLength):null;
   const row={path,status:r.status,responseMs,bytes,type:type.slice(0,100)};
   if(r.ok&&(path==='/robots.txt'||path==='/sitemap.xml')){
    const body=await r.text();
    row.valid=path==='/robots.txt'?/^Sitemap:\s*https:\/\/nextnearby\.onrender\.com\/sitemap\.xml\s*$/mi.test(body):/<urlset\b/.test(body)&&/<\/urlset>/.test(body);
   }else if(r.body)await r.body.cancel();
   return row;
  }catch{return {path,status:0,responseMs:Math.max(0,now()-start),error:'Request unavailable'}}
 }));
 return {checked,pages,scope:'Server-side response-header timing, not browser load time or Core Web Vitals.'};
}
let cache=null,pending=null;
export async function liveHealth(){
 if(cache&&Date.now()-cache.at<300000)return cache.value;
 if(pending)return pending;
 pending=probeSite().then(value=>{cache={at:Date.now(),value};return value}).finally(()=>{pending=null});
 return pending;
}
