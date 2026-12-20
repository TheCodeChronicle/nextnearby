// Explicitly reviewed transitions only. Never infer replacement from a brand or address match.
const safe=v=>{try{const u=new URL(v);return u.protocol==='https:'&&!u.username&&!u.password}catch{return false}};
export function replacementRows(registry,records,developments){
 const businesses=new Map(registry.businesses.map(r=>[r.id,r])),devs=new Map(registry.developments.map(r=>[r.id,r])),known=new Set(records.map(r=>r.id));
 const out=[];
 const a=businesses.get('anthony-s-corner-on-42-clayton-50');
 if(a&&known.has(a.id)&&a.town==='Clayton'&&/formerly Boba Beans Bistro/i.test(a.location||'')&&safe(a.source)&&safe(a.supporting_source))out.push({town:a.town,former:'Boba Beans Bistro',next:a.name,location:'50 Neuse River Parkway, Suite 1',status:'Reported tenant transition',note:'Registry identifies the former tenant; current listing and shopping-center publication are cited. Application match is unconfirmed.',source:a.source,support:a.supporting_source,checked:a.verified,route:'/businesses/'+a.id+'/'});
 const b=devs.get('north-hills-bistro');
 if(b&&b.town==='Raleigh'&&/replacement for Las Ramblas/i.test(b.name)&&safe(b.source))out.push({town:b.town,former:'Las Ramblas',next:'New European bistro (developer announcement)',location:'North Hills',status:'Announced replacement',note:b.status,source:b.source,checked:b.checked,route:'/business-verification/'});
 const d=businesses.get('chick-fil-a-garner-existing');
 if(d&&known.has(d.id)&&/replacement not confirmed/i.test(d.name)&&safe(d.source))out.push({town:d.town,former:'Not established',next:'Chick-fil-A replacement lead',location:d.location,status:'Unconfirmed lead',note:'Existing restaurant is listed; no replacement tenant or opening is established.',source:d.source,checked:d.verified,route:'/businesses/'+d.id+'/'});
 return out;
}
export function replacementBody(rows,esc){
 return '<section class="hero"><h1>What’s replacing it?</h1><p>Track documented tenant changes, redevelopment announcements and unresolved replacement leads. A vacant property is not proof of a new tenant.</p></section>'+['Reported tenant transition','Announced replacement','Unconfirmed lead'].map(status=>'<section><h2>'+esc(status)+'</h2>'+(!rows.some(r=>r.status===status)?'<p>No reviewed records in this category.</p>':'')+rows.filter(r=>r.status===status).map(r=>'<article><h3>'+esc(r.former)+' → '+esc(r.next)+'</h3><p>'+esc(r.town)+' · '+esc(r.location)+'</p><p>'+esc(r.note)+'</p><p>Source checked '+esc(r.checked||'unknown')+' · <a href="'+esc(r.source)+'" rel="noopener noreferrer">Source</a>'+(r.support?' · <a href="'+esc(r.support)+'" rel="noopener noreferrer">Supporting source</a>':'')+' · <a href="'+esc(r.route)+'">Directory record</a></p></article>').join('')+'</section>').join('')+'<p>Coverage is limited to reviewed transitions. We do not infer closures, tenant changes or opening dates from nearby records.</p><p><a href="/business-discovery/">Business discovery</a> · <a href="/opening-calendar/">Opening calendar</a></p>';
}
