import cards from './docs/business-cards.js';
// The dashboard reports coverage, not a forecast of actual local activity.
const allowed=['open','coming_soon','announced','approved','under_review','proposed'];
export function townPulse({slug,town,records,events,today}){
 const start=new Date(Date.parse(today+'T00:00:00Z')-29*86400000).toISOString().slice(0,10);
 const previous=new Date(Date.parse(today+'T00:00:00Z')-59*86400000).toISOString().slice(0,10);
 const local=records.filter(r=>r.place===town&&allowed.includes(r.status)&&/^[a-z0-9-]+$/.test(r.id));
 const seen=new Set();
 const observed=events.filter(r=>r&&r.slug===slug&&typeof r.name==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(r.date)&&r.date>=previous&&r.date<=today&&['Record added','Recorded status changed'].includes(r.event)).filter(r=>{const k=JSON.stringify([r.id||r.name,r.date,r.event,r.stage]);if(seen.has(k))return false;seen.add(k);return true});
 const recent=observed.filter(r=>r.date>=start).sort((a,b)=>b.date.localeCompare(a.date)||a.name.localeCompare(b.name));
 return {town,slug,asOf:today,local,coming:local.filter(r=>r.status==='coming_soon'),announced:local.filter(r=>r.status==='announced'),open:local.filter(r=>r.status==='open'),recent,previous:observed.filter(r=>r.date<start).length};
}
export function pulseBody(p,esc,renderCard=r=>cards.card({...r,name:r.label,town:r.place})){
 const stat=(name,n)=>'<div><dt>'+esc(name)+'</dt><dd>'+n+'</dd></div>';
 const business=(rows)=>rows.length?'<div class="nn-cards">'+rows.slice(0,5).map(renderCard).join('')+'</div>':'<p>No matching business records currently published.</p>';
 return '<section class="nn-community" id="town-pulse"><h2>'+esc(p.town)+' activity snapshot</h2><p>Published tracker coverage as of '+esc(p.asOf)+'. These are recorded observations and listings, not a census of development activity or confirmed opening dates.</p><dl class="nn-community-metrics">'+stat('Updates in last 30 days',p.recent.length)+stat('Updates in prior 30 days',p.previous)+stat('Coming soon',p.coming.length)+stat('Announced',p.announced.length)+stat('Reported open',p.open.length)+'</dl><h3>Recent observations</h3>'+(p.recent.length?'<ul>'+p.recent.slice(0,5).map(r=>'<li><a href="/search/?q='+encodeURIComponent(r.name)+'&amp;town='+encodeURIComponent(p.town)+'">'+esc(r.name)+'</a> — '+esc(r.date)+' · '+esc(r.event)+'</li>').join('')+'</ul>':'<p>No matching observations in the last 30 days. This does not mean no development occurred.</p>')+'<p><a href="/updates/?days=30&amp;town='+esc(p.slug)+'">All recent local updates</a></p><h3>Coming soon</h3>'+business(p.coming)+'<h3>Announced businesses</h3>'+business(p.announced)+'<p><a href="/business-discovery/?town='+encodeURIComponent(p.town)+'">Explore local business records</a> · <a href="/opening-calendar/?town='+encodeURIComponent(p.town)+'">Local opening calendar</a> · <a href="/source-health/">Source coverage</a></p></section>';
}
