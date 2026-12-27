// Review-only envelope validation, independent of authentication and storage transport.
import {createHash} from 'node:crypto';
const MAX_BYTES=2_000_000;
const DIGEST=/^[a-f0-9]{64}$/;

export function validateMunicipalEvidence(raw){
 if(!Buffer.isBuffer(raw)||raw.length===0||raw.length>MAX_BYTES)throw Error('Invalid evidence size');
 let report;
 try{report=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(raw))}catch{throw Error('Invalid evidence JSON')}
 if(!report||report.schema_version!==1||report.publication_allowed!==false||
    report.manual_review!==true||report.claim_verified!==false||report.status!=='review_required'||
    !DIGEST.test(typeof report.document_sha256==='string'?report.document_sha256:'')||
    !['html','pdf'].includes(report.document_kind)||!Array.isArray(report.records)||!report.records.length||
    report.records.some(r=>!r||typeof r!=='object'||Array.isArray(r)||r.claim_verified!==false||r.manual_review!==true||r.publish===true))
   throw Error('Invalid review envelope');
 return {documentSha256:report.document_sha256,payloadSha256:createHash('sha256').update(raw).digest('hex'),report};
}
