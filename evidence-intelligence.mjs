import {tenantCheck} from './traffic/tenant-checks.mjs';
// Evidence describes the recorded claim, not an independent probability of opening.
const claims={open:"The registry records an opening. Current operating status and hours may have changed.",coming_soon:"A future opening is reported; timing is subject to change.",announced:"A business or tenant announcement is recorded. An opening is not established.",approved:"An approval is recorded. Construction and opening are not established.",under_review:"A planning review is recorded. Approval and opening are not established.",proposed:"A proposal is recorded. Approval and opening are not established."};
export function evidenceRecord(row,asOf){
 if(!row)return null;
 let host="Source unavailable";
 try{const u=new URL(row.source);if(u.protocol==="https:"&&!u.username&&!u.password)host=u.hostname;}catch{}
 const validDate=v=>typeof v==="string"&&/^\d{4}-\d{2}-\d{2}$/.test(v)&&Number.isFinite(Date.parse(v+"T00:00:00Z"))&&new Date(v+"T00:00:00Z").toISOString().slice(0,10)===v;
 const checked=validDate(row.verified)&&validDate(asOf)&&row.verified<=asOf?row.verified:null;
 const age=checked?(Date.parse(asOf)-Date.parse(checked))/86400000:null;
 return {host,checked,age,review:row.review_due||age===null||age>90,match:row.match||"Evidence classification unavailable",claim:claims[row.status]||"Review the cited source for the recorded claim.",supporting:Boolean(row.supporting_source)};
}
export function businessEvidence(row,asOf,esc){
 const e=evidenceRecord(row,asOf);
 if(!e)return '<section aria-label="Evidence details"><h2>Evidence details</h2><p>No matching structured evidence record was found. Review the original directory and cited source.</p></section>';
 const pairs=[["Evidence classification",e.match],["Source host",e.host],["Last recorded source check",e.checked||"Unavailable"],["Review status",e.review?"Review needed":"Within 90-day review window"],["Supporting source",e.supporting?"Additional source listed":"No additional source listed"]];
 const check=tenantCheck(row,asOf);
 if(check)pairs.push(['Tenant evidence · '+check.checked,check.note]);
 return '<section class="nn-evidence" aria-label="Evidence details"><h2>Evidence details</h2><dl>'+pairs.map(([k,v])=>'<dt>'+esc(k)+'</dt><dd>'+esc(v)+'</dd>').join("")+'</dl>'+(check?.operator?'<p><a href="'+esc(check.operator)+'" rel="noopener noreferrer">Business location and hours</a></p>':'')+'<p>'+esc(e.claim)+'</p><p>A review date is not a guarantee of accuracy or current status. No probability of opening is calculated.</p></section>';
}
export function projectEvidence(r,esc){
 let host="Source unavailable";try{const u=new URL(r.record_source);if(u.protocol==="https:"&&!u.username&&!u.password)host=u.hostname;}catch{}
 return '<section class="nn-evidence" aria-label="Evidence details"><h2>Evidence details</h2><p>Evidence classification: municipal development record.</p><p>Source host: '+esc(host)+'</p><p>Source check date is not provided in this published project record. A reported planning or construction stage is not evidence of a business opening.</p></section>';
}
