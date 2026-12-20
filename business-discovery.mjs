// A source check is not an opening date. Only explicitly supported opening dates qualify.
const date=v=>typeof v==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(v)&&Number.isFinite(Date.parse(v))&&new Date(v).toISOString().slice(0,10)===v;
const https=v=>{try{const u=new URL(v);return u.protocol==='https:'&&!u.username&&!u.password}catch{return false}};
export function discoveryRows(registry,records,today){
 const known=new Set(records.map(r=>r.id)),seen=new Set();
 return registry.filter(r=>known.has(r.id)&&/^[a-z0-9-]+$/.test(r.id)&&typeof r.name==='string'&&typeof r.town==='string'&&https(r.source)&&!seen.has(r.id)&&(seen.add(r.id),true)).map(r=>{
 const checked=date(r.verified)&&r.verified<=today?r.verified:null;
 const opened=r.status==='open'&&date(r.opening_date)&&r.opening_date<=today&&https(r.opening_date_source)?r.opening_date:null;
 const recent=opened&&Date.parse(today)-Date.parse(opened)<90*86400000;
 const group=recent?'recent':r.status==='open'?'open':r.status==='coming_soon'?'soon':r.status==='announced'?'announced':'planning';
 return {id:r.id,name:r.name,town:r.town,group,checked,opened,review:!checked||r.review_due===true||Date.parse(today)-Date.parse(checked)>90*86400000,source:r.source,openingSource:opened?r.opening_date_source:null};
 }).sort((a,b)=>(b.opened||'').localeCompare(a.opened||'')||(b.checked||'').localeCompare(a.checked||'')||a.name.localeCompare(b.name));
}
export const discoveryGroups=[['recent','Recently opened — dated evidence'],['open','Reported open — recent opening date not established'],['soon','Coming soon — timing may change'],['announced','Announced — opening not established'],['planning','Planning records — not confirmed openings']];
export function discoveryBody(rows,esc){
 const towns=[...new Set(rows.map(r=>r.town))].sort();
 return '<section class="hero"><h1>Discover new businesses</h1><p>Explore reported openings, upcoming businesses and announcements. A source verification date is not an opening date.</p></section><label for="business-discovery-town">Community</label><select id="business-discovery-town"><option value="">All communities</option>'+towns.map(t=>'<option>'+esc(t)+'</option>').join('')+'</select><label><input type="checkbox" id="business-discovery-following"> My towns only</label><p id="business-discovery-status" role="status"></p>'+discoveryGroups.map(([key,label])=>'<section data-discovery-group><h2>'+esc(label)+'</h2>'+(!rows.some(r=>r.group===key)?'<p>No qualifying records in the published snapshot. Coverage may be incomplete.</p>':'')+'<ul>'+rows.filter(r=>r.group===key).map(r=>'<li data-discovery-town="'+esc(r.town)+'"><a href="/businesses/'+r.id+'/">'+esc(r.name)+'</a> — '+esc(r.town)+' · '+(r.opened?'Opening date '+esc(r.opened)+' · <a href="'+esc(r.openingSource)+'" rel="noopener noreferrer">Opening date evidence</a>':r.group==='open'?'Opening date unavailable':'')+' · Source checked '+esc(r.checked||'unknown')+(r.review?' · Review needed':'')+' · <a href="'+esc(r.source)+'" rel="noopener noreferrer">Source</a> · <button type="button" data-watch-business="'+esc(r.id)+'" aria-pressed="false">Watch business</button></li>').join('')+'</ul></section>').join('')+'<p><a href="/business-verification/">Full business directory</a></p><script src="/my-towns.js" defer></script><script src="/business-discovery.js" defer></script><script src="/business-watchlist.js" defer></script>';
}
