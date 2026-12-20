// Property candidates are municipal development records, not active listings.
const safe=v=>{try{const u=new URL(v);return u.protocol==='https:'&&!u.username&&!u.password}catch{return false}};
export function propertyRows(projects,details){
 const seen=new Set(),rows=[];
 for(const r of projects){
 if(!r||r.group!=='business'||! /^[a-f0-9]{32}$/.test(r.id)||seen.has(r.id)||typeof r.name!=='string'||typeof r.town!=='string'||!safe(r.record_source)||r.date_conflict)continue;
 const name=r.name;
 if(/charging station|sign permit|roof repair|envelope improvements|electrical|demolition|fire alarm/i.test(name))continue;
 const kind=/outparcel|pad site/i.test(name)?'Outparcels and pad sites':/shopping center|retail center|commercial center|shopping plaza|retail plaza/i.test(name)?'Retail and shopping centers':/business park|industrial park|industrial center|warehouse|distribution center/i.test(name)?'Industrial and business parks':/flex space|flex building|shell building|office building/i.test(name)?'Office, flex and shell buildings':null;
 if(!kind)continue;
 seen.add(r.id);rows.push({id:r.id,name,town:r.town,county:r.county||'',stage:r.stage||'Unknown',kind,source:r.record_source,route:details.get(r.id)||null});
 }
 return rows.sort((a,b)=>a.town.localeCompare(b.town)||a.name.localeCompare(b.name));
}
export function propertyBody(rows,esc){
 const opts=values=>values.map(v=>'<option>'+esc(v)+'</option>').join('');
 const towns=[...new Set(rows.map(r=>r.town))].sort(),kinds=[...new Set(rows.map(r=>r.kind))].sort();
 return '<section class="hero"><h1>Commercial Property Finder</h1><p>Discover sourced commercial development sites across North Carolina. These are research candidates, not verified available leases or sale listings. Contact the property representative independently to confirm availability.</p></section><div class="filter-grid"><label>Community <select id="property-town"><option value="">All communities</option>'+opts(towns)+'</select></label><label>Property type <select id="property-kind"><option value="">All types</option>'+opts(kinds)+'</select></label></div><label for="property-query">Search property or county</label><input id="property-query" type="search" maxlength="150"><p role="status" id="property-count">'+rows.length+' development candidates</p><div class="grid" id="property-results">'+rows.map(r=>'<article data-property-town="'+esc(r.town)+'" data-property-kind="'+esc(r.kind)+'" data-property-query="'+esc([r.name,r.town,r.county,r.stage].join(' '))+'"><h2>'+esc(r.name)+'</h2><p>'+esc(r.town)+(r.county?' · '+esc(r.county)+' County':'')+'</p><p>'+esc(r.kind)+' · '+esc(r.stage)+'</p><p>Lease or sale availability not verified.</p><p><a href="'+esc(r.source)+'" rel="noopener noreferrer">Original source</a> · <a href="'+(r.route?'/'+esc(r.route)+'/':'/search/?q='+encodeURIComponent(r.name)+'&amp;town='+encodeURIComponent(r.town))+'">Development details</a></p></article>').join('')+'</div><p>Records can overlap and may include existing properties, expansions or proposals. No pricing or tenant availability is inferred.</p><p><a href="/market/">Market Explorer</a> · <a href="/business-discovery/">Business Discovery</a></p><script src="/property-finder.js" defer></script>';
}
