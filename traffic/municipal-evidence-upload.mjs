// Standalone owner-only review report upload handler; not mounted in production.
const LIMIT=2000000;
export function municipalEvidenceUpload({authorize,receive,enabled=()=>false}={}){
 if(typeof authorize!=='function'||typeof receive!=='function')throw new TypeError('Owner authorization and receiver required');
 let active=false;
 return async function upload(req){
  if(req.method!=='POST')return {status:405};
  if(!enabled())return {status:503};
  try{if(await authorize(req)!==true)return {status:401}}catch{return {status:401}}
  if(req.headers['content-type']?.split(';')[0].trim().toLowerCase()!=='application/json')return {status:415};
  const length=req.headers['content-length'];
  if(length!==undefined&&(!/^\d+$/.test(length)||Number(length)>LIMIT))return {status:413};
  if(active)return {status:429};
  active=true;
  try{
   const chunks=[];let total=0;
   for await(const chunk of req){
    const data=Buffer.isBuffer(chunk)?chunk:Buffer.from(chunk);
    total+=data.length;
    if(total>LIMIT)return {status:413};
    chunks.push(data);
   }
   if(!total)return {status:400};
   // Session may expire or be revoked while receiving the body.
   if(await authorize(req)!==true)return {status:401};
   return await receive(Buffer.concat(chunks));
  }catch{return {status:503}}
  finally{active=false}
 };
}
