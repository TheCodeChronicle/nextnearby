// Check the consented tracker connection without storing a visit or sending credentials.
export async function checkAnalytics(owner,request=fetch){
 for(const origin of ['https://explorenextnearby.com','https://www.explorenextnearby.com']){
  const r=await request(owner+'/check',{method:'POST',headers:{Origin:origin,'Content-Type':'text/plain'},body:'check',redirect:'error',credentials:'omit',signal:AbortSignal.timeout(15000)});
  if(r.status!==204||r.headers.get('access-control-allow-origin')!==origin)
   throw Error('Analytics connection rejected for '+origin+' (HTTP '+r.status+'). Check the owner release and NN_PUBLIC_ORIGIN.');
 }
}
