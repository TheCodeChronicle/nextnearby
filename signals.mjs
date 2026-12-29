const service='https://nextnearby-traffic.onrender.com';
const site='https://nextnearby.onrender.com';
const day=86400000;
export function ground(town,route,esc,photos=false){
 if(!town)return '';
 return `<section data-ground="${esc(town)}" data-route="/${esc(route)}/"><h2>Confirm on the ground</h2><p>What did you see here? Tap once to send a private observation for review. Only public evidence can change the listing.</p>
 ${photos?'<label>Optional storefront photo <input type="file" accept="image/jpeg,image/png,image/webp"></label><p>Use your own photo without people, plates or private details. A small preview goes to moderators and is removed on review.</p>':''}
 <div class="nn-actions"><button type="button" value="opening">Looks open</button><button type="button" value="construction">Still under construction</button><button type="button" value="closure">Closed / Cancelled</button></div><p role="status"></p></section><script defer src="/ground.js"></script>`;
}
export function badge(b,esc){
 if(!b||b.status!=='open'||b.review_due||!/^[a-z0-9-]+$/.test(b.id))return '';
 const img='<img loading="lazy" width="320" height="86" style="max-width:100%;height:auto" src="'+service+'/badge/'+b.id+'.svg" alt="Check '+esc(b.name)+' in '+esc(b.town)+' on NextNearby">';
 return '<section><h2>Source verification</h2>'+img+'<details><summary>Embed this location’s live badge</summary><p>Keep the link so readers can check the address and source.</p><textarea readonly aria-label="Badge HTML">'+esc('<a href="'+site+'/businesses/'+b.id+'/">'+img+'</a>')+'</textarea></details></section>';
}
export function launches(rows,asOf,esc){
 const recent=rows.filter(b=>b?.status==='open'&&!b.review_due&&Date.parse(asOf)>=Date.parse(b.verified)&&Date.parse(asOf)-Date.parse(b.verified)<31*day).sort((a,b)=>b.verified.localeCompare(a.verified)).slice(0,3);
 if(!recent.length)return '';
 return '<section class="nn-launch"><h2>Now open</h2><p>Recently checked locations. Check dates can differ from opening dates.</p><div class="nn-cards">'+recent.map(b=>'<article><small>Reported open · Source checked '+esc(b.verified)+'</small><h3><a href="/businesses/'+esc(b.id)+'/">'+esc(b.name)+'</a></h3><p>'+esc(b.town)+' · '+esc(b.location||'See listing')+'</p></article>').join('')+'</div></section>';
}
export function enrich(r,history,months,asOf){
 const status_history=(history[r.id]||[]).filter(e=>e.id===r.id&&e.date<=asOf&&['Record added','Recorded status changed'].includes(e.event)).map(({date,event,previous_stage,stage})=>({date,event,previous_stage,stage})).sort((a,b)=>a.date.localeCompare(b.date));
 // Use the end of a reported month to avoid flagging a project too early.
 const times=Object.values(months[r.id]||{}).filter(x=>/^\d{4}-(0[1-9]|1[012])$/.test(x)&&x<=asOf.slice(0,7)).map(x=>Date.UTC(+x.slice(0,4),+x.slice(5),0));
 const last=Math.max(...times,...status_history.map(e=>Date.parse(e.date)));
 const stage=String(r.stage||'').toLowerCase();
 const activity=/^(withdrawn|cancelled|canceled)$/.test(stage)?(stage==='withdrawn'?'Withdrawn':'Cancelled'):
 !/^(open|closed|completed|denied|rejected)$/.test(stage)&&!r.date_conflict&&Number.isFinite(last)&&Date.parse(asOf)-last>=180*day?'Dormant · No tracked update in 180+ days':'';
 const text=[r.name,r.description,r.kind].join(' ');
 const topics=[['TRC filing',/\bTRC\b|technical review committee/i],['Rezoning',/\brezon(?:e|ing)/i],['Land-use hearing',/\bhearing\b/i]].filter(([label,re])=>re.test(text)&&(label!=='Land-use hearing'||/land.use|zon(e|ing)|subdivision|site plan|annexation/i.test(text))).map(([label])=>label);
 return {status_history,activity,topics};
}
export function lead(r,review,esc){
 const approved=review?.source===r.record_source&&review?.approved===true&&typeof review.sentence==='string'&&review.sentence.length<=240&&review.sentence.trim();
 const first=r.description.match(/^(.{30,200}?[.!?])(?:\s|$)/)?.[1];
 const sentence=approved||(!/^(location|case|file|TRC[- :]|SITE\d)/i.test(r.description)&&first);
 return (sentence?'<p class="nn-summary">'+esc(sentence)+'</p>'+ (approved&&review.caseNumber?'<small>Case '+esc(review.caseNumber)+'</small>':''):'')+(r.activity?'<p><strong>'+esc(r.activity)+'</strong> · Check the municipal source for current status.</p>':'');
}
export function weekly(rows,details,asOf){
 const events=[];
 for(const r of rows)for(const e of r.status_history){
  const age=(Date.parse(asOf)-Date.parse(e.date))/day;
  if(!(age>=0&&age<7)||!/^[a-z0-9-]+$/.test(r.slug))continue;
  const change=e.event==='Recorded status changed'?[e.previous_stage||'Unknown',e.stage||'Unknown'].join(' → ').replaceAll('_',' '):'Record added';
  events.push({id:r.id,slug:r.slug,town:r.town,name:r.name,route:details.has(r.id)?'/'+details.get(r.id)+'/':'/'+r.slug+'/',date:e.date,change,topics:r.topics});
 }
 return {asOf,events:events.sort((a,b)=>b.date.localeCompare(a.date))};
}
export const digestPanel=`<section id="nn-weekly"><h2>My Towns this week</h2><output>Loading your preview…</output><ul></ul>
 <form><fieldset><legend>Weekly digest preferences</legend><label><input type="checkbox" value="weekly-email"> Email</label> <label><input type="checkbox" value="weekly-sms"> SMS</label></fieldset>
 <fieldset><legend>NextNearby Pro · Paid plan preview</legend><p>New TRC filings, rezoning requests and land-use hearings in followed towns.</p><label><input type="checkbox" value="pro-email"> Instant email</label> <label><input type="checkbox" value="pro-webhook"> Webhook</label></fieldset><details><summary>Preview matching Pro updates</summary><p data-pro-count></p><ul data-pro-list></ul></details>
 <p>Preferences stay on this device. Delivery and billing are off. Clear all boxes and save to remove your choices.</p><button>Save preferences</button><p role="status"></p></form></section><script defer src="/town-digest.js"></script>`;
