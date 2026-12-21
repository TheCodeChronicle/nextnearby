// Join observations to their current published record. No inference from names.
const stages=new Set(['under review','proposed','future proposal','hearing noticed','hearing listed','design proposed','permit reported','decision unconfirmed']);
export function radarRows(projects,events,day){
 const byId=new Map(projects.map(p=>[p.id,p])),latest=new Map();
 const start=new Date(Date.parse(day)-29*86400000).toISOString().slice(0,10);
 for(const e of events){
  if(!e||!['Record added','Recorded status changed'].includes(e.event)||!/^\d{4}-\d{2}-\d{2}$/.test(e.date)||e.date<start||e.date>day||!Number.isFinite(Date.parse(e.date))||new Date(e.date).toISOString().slice(0,10)!==e.date)continue;
  const p=byId.get(e.id);
  if(!p||!(/^[a-f0-9]{32}$/).test(p.id)||p.slug!==e.slug||!stages.has(p.stage)||!['business','homes','other'].includes(p.group))continue;
  try{const url=new URL(p.record_source);if(url.protocol!=='https:'||url.username||url.password)continue}catch{continue}
  if((latest.get(e.id)?.date||'')>=e.date)continue;
  latest.set(e.id,{...p,date:e.date,event:e.event});
 }
 return [...latest.values()].sort((a,b)=>b.date.localeCompare(a.date)||a.town.localeCompare(b.town)||a.name.localeCompare(b.name));
}
export function radarBody(rows,details,esc){
 const places=new Map(rows.map(p=>[p.slug,p.town]));
 const options=[...places].sort((a,b)=>a[1].localeCompare(b[1])).map(([slug,town])=>'<option value="'+esc(slug)+'">'+esc(town)+'</option>').join('');
 const groups={business:'Commercial',homes:'Housing',other:'Other development'};
 return '<link rel="stylesheet" href="/community-feed.css"><section class="hero"><p class="eyebrow">Last 30 days</p><h1>Development radar</h1><p>New records and status changes for proposals, hearings and permits. Dates show when NextNearby recorded a change. A listing does not confirm construction or an opening.</p></section>'+
 '<section id="community-feed"><div class="community-controls"><label for="radar-town">Community</label><select id="radar-town"><option value="">All communities</option>'+options+'</select><label for="radar-type">Type</label><select id="radar-type"><option value="">All types</option><option value="business">Commercial</option><option value="homes">Housing</option><option value="other">Other development</option></select></div>'+
 '<p id="radar-count" role="status">'+rows.length+' matching records</p><div class="community-results">'+rows.map(p=>{
  const link=details.has(p.id)?'/'+details.get(p.id)+'/':'/search/#project='+p.id;
  return '<article class="community-item" data-place="'+esc(p.slug)+'" data-group="'+p.group+'"><small>'+esc(p.date)+' · '+esc(p.event)+'</small><h2><a href="'+esc(link)+'">'+esc(p.name)+'</a></h2><p>'+esc(p.town)+' · '+groups[p.group]+'</p><p>Recorded stage · '+esc(p.stage)+'</p>'+(p.date_conflict?'<p>Milestone dates disputed</p>':'')+'<a rel="noopener noreferrer" href="'+esc(p.record_source)+'">Review source ↗</a></article>';
 }).join('')+'</div><p>Coverage varies by town. <a href="/source-health/">Check source coverage</a> · <a href="/updates/">All recorded changes</a></p></section><script defer src="/radar.js"></script>';
}
