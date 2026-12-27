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
 return '<section class="nn-evidence" aria-label="Evidence details"><h2>Evidence details</h2><p>Evidence classification: municipal development record.</p><p>Source host: '+esc(host)+'</p><p>Source check date is not provided in this published project record. A reported planning or construction stage is not evidence of a business opening.</p>'+durhamAgendaLinks(r)+'</section>';
}

// Verified agenda references only. A shared name is not a case identifier.
const durhamAgendas=[["12082026-3639",["Z2500043","Z2600013","Z2500031","Z2600006","Z2600008","Z2500042A"]],["11102026-3605",["Z2600010","Z2600034","Z2600012","Z2500043"]],["10132026-3582",["Z2500026","Z2500024","Z2500047","Z2600011"]],["08112026-3526",["Z2400042","Z2500026"]],["07142026-3496",["Z2600003A","Z2500036","Z2500039"]],["06092026-3466",["Z2400035","Z2500034","Z2500035","Z2600009"]],["05122026-3452",["Z2500038","Z2500032","Z2600002"]],["04142026-3416",["Z2400042","Z2500041","Z2500028"]],["02102026-3355",["Z2500011","Z2400033","Z2500017","Z2400043"]]];
// Commission meeting dates, not the later dates when minutes were adopted.
// Match by meeting AND case. Never propagate these motions to project stage.
const minuteEvidence={
 '11102026-3605':{Z2600010:'passed',Z2600034:'failed',Z2600012:'failed',Z2500043:'staff'},
 '10132026-3582':{Z2500026:'passed',Z2500024:'unclear',Z2500047:'unclear',Z2600011:'unclear'},
 '08112026-3526':{Z2400042:'failed',Z2500026:'continued'},
 '07142026-3496':{Z2600003A:'passed',Z2500036:'passed',Z2500039:'passed'},
 '06092026-3466':{Z2400035:'failed',Z2500034:'failed',Z2500035:'unclear',Z2600009:'unclear'},
 '05122026-3452':{Z2500038:'passed',Z2500032:'passed',Z2600002:'passed'},
 '04142026-3416':{Z2400042:'unclear',Z2500041:'passed',Z2500028:'passed'},
 '02102026-3355':{Z2500011:'failed',Z2400033:'unclear',Z2500017:'unclear',Z2400043:'passed'}
};
const motionLabels={
 "passed": "Commission recommended approval.",
 "failed": "Motion to recommend approval failed.",
 "staff": "Referred back to staff.",
 "continued": "Continued to a later meeting.",
 "unclear": "Case references in the minutes conflict. Outcome unverified."
};
export function durhamAgendaLinks(row){
 if(row.slug!=='durham')return '';
 let url;
 try{url=new URL(row.record_source)}catch{return ''}
 if(url.origin!=='https://services2.arcgis.com'||url.pathname!=='/G5vR3cOjh6g2Ed8E/arcgis/rest/services/Planning/FeatureServer/17/query'||url.searchParams.getAll('where').length!==1)return '';
 const code=/^A_NUMBER='(Z\d{7}[A-Z]?)'$/.exec(url.searchParams.get('where'))?.[1];
 if(!code)return '';
 const links=durhamAgendas.filter(([,cases])=>cases.includes(code)).map(([file])=>{
  const date=file.slice(4,8)+'-'+file.slice(0,2)+'-'+file.slice(2,4);
  const outcome=minuteEvidence[file]?.[code];
  const minutes=outcome?'<p><a href="https://www.durhamnc.gov/AgendaCenter/ViewFile/Minutes/_'+file+'" rel="noopener noreferrer">Planning Commission minutes (PDF)</a> · <span>'+motionLabels[outcome]+'</span></p>':'';
  return '<li><a href="https://www.durhamnc.gov/AgendaCenter/ViewFile/Agenda/_'+file+'" rel="noopener noreferrer"><time datetime="'+date+'">'+date+'</time> · '+code+' (PDF)</a>'+minutes+'</li>';
 });
 if(!links.length)return '';
 return '<h3>Durham Planning Commission agendas</h3><ul>'+links.join('')+'</ul><p>Agenda listings show scheduled items. They do not confirm a hearing, vote or approval.</p>'+(links.some(link=>link.includes('/Minutes/'))?'<p>Commission recommendations are advisory. Final decisions require separate evidence.</p>':'');
}

export function durhamTownEvidence(html,rows){
 const byCode=new Map();
 for(const row of rows){
  const links=durhamAgendaLinks(row);
  if(!links)continue;
  const code=new URL(row.record_source).searchParams.get('where').split("'")[1];
  byCode.set(code,links);
 }
 return html.replace(/(<article class="card nn-municipal-development"[^>]*><div class="row">(?:(?!<\/div>)[^\n])*?<span class="case">(Z\d{7}[A-Z]?)<\/span><\/div><h3>[^<]*<\/h3>)(?:<details data-nn-durham-agenda>[\s\S]*?<\/details>)?/g,
  (all,heading,code)=>{
   const links=byCode.get(code);
   return !links?heading:heading+'<details data-nn-durham-agenda><summary>Durham Planning Commission agendas</summary>'+links.slice(links.indexOf('<ul>'))+'</details>';
  });
}
