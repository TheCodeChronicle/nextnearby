// Community intelligence measures published records, not population or market demand.
export function communityMetrics(rows,months,events,slug,asOf){
 const valid=/^\d{4}-(0[1-9]|1[0-2])$/;
 const end=asOf.slice(0,7);
 if(!valid.test(end))throw Error("Invalid report date");
 const [year,month]=end.split("-").map(Number);
 const buckets=Array.from({length:6},(_,i)=>{const d=new Date(Date.UTC(year,month-7+i,1));return {month:d.toISOString().slice(0,7),proposed:0,approved:0,construction_start:0,completed:0}});
 const byMonth=new Map(buckets.map(b=>[b.month,b]));
 const mix={business:0,homes:0,other:0};
 const stages=new Map(),ids=new Set();let dated=0;
 for(const r of rows){
  if(r.slug!==slug||ids.has(r.id))continue;
  ids.add(r.id);
  if(Object.hasOwn(mix,r.group))mix[r.group]++;
  const stage=r.stage||"unknown";stages.set(stage,(stages.get(stage)||0)+1);
  const entries=Object.entries(months[r.id]||{}).filter(([k,m])=>["proposed","approved","construction_start","completed"].includes(k)&&typeof m==="string"&&valid.test(m)&&m<=end&&!r.date_conflict);
  if(entries.length)dated++;
  for(const [k,m] of entries){const bucket=byMonth.get(m);if(bucket)bucket[k]++}
 }
 const start=new Date(Date.parse(asOf+"T00:00:00Z")-29*86400000).toISOString().slice(0,10);
 const recent=events.filter(e=>e.slug===slug&&ids.has(e.id)&&e.date>=start&&e.date<=asOf&&["Record added","Recorded status changed"].includes(e.event));
 return {total:ids.size,mix,stages:[...stages].sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0])),dated,buckets,observations:recent.length,asOf};
}
export function communityReport(m,esc){
 const fmt=n=>n.toLocaleString("en-US");
 const metrics=[["Published project records",m.total],["Commercial records",m.mix.business],["Housing records",m.mix.homes],["Other records",m.mix.other],["Records with dated milestones",m.dated],["Last 30 days · tracker observations",m.observations]];
 return '<section class="nn-community" aria-label="Community development intelligence"><h2>Community development intelligence</h2><p>Published record activity as of '+esc(m.asOf)+'. Counts may overlap and reflect source coverage, not construction volume, population growth or demand.</p><dl class="nn-community-metrics">'+metrics.map(([k,v])=>'<div><dt>'+esc(k)+'</dt><dd>'+fmt(v)+'</dd></div>').join("")+'</dl><h3>Current reported stages</h3>'+(m.stages.length?'<ul>'+m.stages.map(([stage,n])=>'<li>'+esc(stage.replaceAll("_"," "))+' — '+fmt(n)+'</li>').join("")+'</ul>':'<p>No project stages published.</p>')+'<h3>Reported milestones · six complete months</h3><p>Missing dates are excluded. Zero means no dated milestones in the published records, not no activity.</p><div class="nn-community-scroll"><table><thead><tr><th scope="col">Month</th><th scope="col">Proposals</th><th scope="col">Approvals</th><th scope="col">Starts</th><th scope="col">Completions</th></tr></thead><tbody>'+m.buckets.map(b=>'<tr><th scope="row">'+esc(b.month)+'</th>'+["proposed","approved","construction_start","completed"].map(k=>'<td>'+fmt(b[k])+'</td>').join("")+'</tr>').join("")+'</tbody></table></div></section>';
}
