// Transport-independent storage adapter. Caller must authenticate the owner
// before invoking this module. No public route or production writes are configured.
import {validateMunicipalEvidence} from './municipal-evidence-validation.mjs';
export function municipalEvidenceReceiver({store}={}){
 if(typeof store!=='function')throw new TypeError('Private evidence store required');
 return async function receive(raw){
  let validated;
  try{validated=validateMunicipalEvidence(raw)}catch{return {status:400}}
  try{
   const result=await store({documentSha256:validated.documentSha256,payloadSha256:validated.payloadSha256,report:validated.report});
   if(result?.documentSha256!==validated.documentSha256||!['stored','duplicate','metadata_conflict'].includes(result.status))return {status:502};
   return {status:result.status==='metadata_conflict'?409:200,body:{documentSha256:validated.documentSha256,status:result.status,publication_allowed:false}};
  }catch{return {status:503}}
 };
}
