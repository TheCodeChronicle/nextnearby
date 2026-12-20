// Conservative review signals. No automatic merging, deletion or status changes.
const norm=v=>String(v??'').normalize('NFKC').toLowerCase().replace(/[^\p{L}\p{N}]+/gu,' ').trim();
const validSource=v=>{try{const u=new URL(v);return ['https:','http:'].includes(u.protocol)&&!u.username&&!u.password}catch{return false}};
const terminal=s=>['open','completed','substantially complete','in service'].includes(norm(s));
const early=s=>['proposed','under review','coming soon','announced','approved','under construction'].includes(norm(s));
function group(rows,key){
 const m=new Map();for(const r of rows){const k=key(r);if(!k)continue;if(!m.has(k))m.set(k,[]);m.get(k).push(r)}return [...m.values()].filter(g=>g.length>1);
}
export function qualityReview(projects,businesses,areas,asOf){
 const findings=[];
 function add(kind,town,label,ids,detail){findings.push({kind,town:String(town||'Unknown'),label:String(label||'Unnamed'),ids:ids.filter(x=>typeof x==='string'),detail})}
 for(const g of group(projects,r=>r.id||null))add('duplicate_project_id',g[0].town,g[0].name,g.map(r=>r.id),'Repeated project identifier; inspect source records.');
 for(const g of group(businesses,r=>r.id||null))add('duplicate_business_id',g[0].town,g[0].name,g.map(r=>r.id),'Repeated business identifier.');
 for(const g of group(businesses,r=>{const a=norm(r.location),n=norm(r.name),t=norm(r.town);return a&&n&&t&&/\d/.test(a)?[t,n,a].join('|'):null})){
  if(new Set(g.map(r=>r.id)).size>1)add('possible_duplicate_location',g[0].town,g[0].name,g.map(r=>r.id),'Same normalized business name and numbered location; review before merging.');
  if(g.some(r=>terminal(r.status))&&g.some(r=>early(r.status)))add('possible_status_conflict',g[0].town,g[0].name,g.map(r=>r.id),'Open and earlier-stage records share the same normalized location.');
 }
 const pmap=new Map();for(const p of projects){if(p.id)pmap.set(p.id,p)}
 for(const b of businesses){const p=pmap.get(b.project_key);if(p&&norm(p.town)===norm(b.town)&&((terminal(b.status)&&early(p.stage))||(early(b.status)&&terminal(p.stage))))add('linked_status_review',b.town,b.name,[b.id,p.id],'Linked municipal and business stages differ; construction completion does not establish an opening.');
 if(!validSource(b.source))add('missing_business_source',b.town,b.name,[b.id],'Primary evidence URL missing or invalid.');
 const d=Date.parse(b.verified);if(!Number.isFinite(d)||d>Date.parse(asOf)||Date.parse(asOf)-d>90*86400000||b.review_due===true)add('business_recheck',b.town,b.name,[b.id],'Verification date missing, overdue or flagged for review.');}
 for(const p of projects){if(!validSource(p.record_source))add('missing_project_source',p.town,p.name,[p.id],'Record source missing or invalid.');}
 for(const a of areas){if(a.records===0||a.businesses===0)add('coverage_gap',a.name,a.name,[],'No published '+(a.records===0&&a.businesses===0?'project or business records':a.records===0?'project records':'business registry records')+' in this snapshot; not proof of no development.');}
 const counts={};for(const f of findings)counts[f.kind]=(counts[f.kind]||0)+1;
 return {asOf,total:findings.length,counts,findings:findings.sort((a,b)=>a.kind.localeCompare(b.kind)||a.town.localeCompare(b.town)||a.label.localeCompare(b.label)).slice(0,500),truncated:findings.length>500};
}
