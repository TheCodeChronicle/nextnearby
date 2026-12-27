// Private REST transport for a future server-only RPC. Disabled until deployed.
export function municipalEvidenceRestStore({env=process.env,request=fetch}={}){
 return async function store({documentSha256,payloadSha256,report}){
  if(env.NN_EVIDENCE_UPLOADS!=='enabled'||!env.NN_SUPABASE_SECRET)throw Error('Evidence storage unavailable');
  const base=new URL(env.NN_SUPABASE_URL);
  if(base.protocol!=='https:'||!/^([a-z0-9]+)\.supabase\.co$/.test(base.hostname)||base.username||base.password||base.port||base.pathname!=='/'||base.search||base.hash)throw Error('Invalid database configuration');
  const result=await request(new URL('/rest/v1/rpc/nn_store_municipal_evidence',base),{
   method:'POST',headers:{apikey:env.NN_SUPABASE_SECRET,'Content-Type':'application/json'},
   body:JSON.stringify({p_document_sha256:documentSha256,p_payload:report}),
   redirect:'error',signal:AbortSignal.timeout(8000)
  });
  if(!result.ok)throw Error('Evidence storage rejected');
  const row=await result.json();
  if(row?.documentSha256!==documentSha256||!['stored','duplicate','metadata_conflict'].includes(row.status))throw Error('Evidence readback failed');
  return {documentSha256,status:row.status};
 };
}
