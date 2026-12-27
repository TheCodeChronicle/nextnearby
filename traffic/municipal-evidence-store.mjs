// Private database adapter. Inject an already-authorized server database client.
// No browser credentials, public endpoint, or production configuration.
export function municipalEvidenceStore({query}={}){
 if(typeof query!=='function')throw new TypeError('Private database query required');
 return async function store({documentSha256,report}){
  if(typeof documentSha256!=='string'||!/^[a-f0-9]{64}$/.test(documentSha256)||report?.document_sha256!==documentSha256||report?.publication_allowed!==false)throw Error('Invalid review');
  const payload=JSON.stringify(report);
  if(Buffer.byteLength(payload)>2000000)throw Error('Oversized review');
  const inserted=await query('INSERT INTO nn_municipal_evidence.reviews(document_sha256,payload) VALUES ($1,$2::jsonb) ON CONFLICT(document_sha256) DO NOTHING RETURNING document_sha256',[documentSha256,payload]);
  const readback=await query('SELECT document_sha256, payload = $2::jsonb AS identical FROM nn_municipal_evidence.reviews WHERE document_sha256=$1',[documentSha256,payload]);
  const row=readback.rows?.[0];
  if(readback.rows?.length!==1||row.document_sha256!==documentSha256||typeof row.identical!=='boolean')throw Error('Storage readback failed');
  if(inserted.rowCount===1){
   if(!row.identical||inserted.rows?.[0]?.document_sha256!==documentSha256)throw Error('Insert verification failed');
   return {documentSha256,status:'stored'};
  }
  if(inserted.rowCount!==0)throw Error('Unexpected insert result');
  return {documentSha256,status:row.identical?'duplicate':'metadata_conflict'};
 };
}
