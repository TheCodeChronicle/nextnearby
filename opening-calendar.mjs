const validDate=v=>typeof v==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(v)&&Number.isFinite(Date.parse(v))&&new Date(v).toISOString().slice(0,10)===v;
const safeSource=v=>{try{const u=new URL(v);return u.protocol==='https:'&&!u.username&&!u.password}catch{return false}};
export function calendarRows(registry,records,today){
 const known=new Set(records.map(r=>r.id)),seen=new Set();
 return registry.filter(r=>known.has(r.id)&&/^[a-z0-9-]+$/.test(r.id)&&['coming_soon','announced'].includes(r.status)&&safeSource(r.source)&&!seen.has(r.id)&&(seen.add(r.id),true)).map(r=>{
 const target=validDate(r.expected_opening_date)&&safeSource(r.expected_opening_source)?r.expected_opening_date:null;
 const group=target?(target>=today?'scheduled':'past'):'undated';
 return {id:r.id,name:r.name,town:r.town,status:r.status,source:r.source,checked:validDate(r.verified)&&r.verified<=today?r.verified:null,target,targetSource:target?r.expected_opening_source:null,group};
 }).sort((a,b)=>(a.target||'9999').localeCompare(b.target||'9999')||a.town.localeCompare(b.town)||a.name.localeCompare(b.name));
}
export function calendarBody(rows,esc){
 const groups=[['scheduled','Upcoming dated opening announcements'],['past','Past target dates — confirmation needed'],['undated','Opening date not published in the registry']];
 const towns=[...new Set(rows.map(r=>r.town))].sort();
 return '<section class="hero"><h1>Upcoming business openings calendar</h1><p>Follow announced and coming-soon businesses. Target dates may change; a past target does not prove a business opened.</p></section><label for="calendar-town">Community</label><select id="calendar-town"><option value="">All communities</option>'+towns.map(t=>'<option>'+esc(t)+'</option>').join('')+'</select><label><input type="checkbox" id="calendar-following"> My towns only</label><p id="calendar-status" role="status"></p>'+groups.map(([key,label])=>'<section><h2>'+label+'</h2>'+(!rows.some(r=>r.group===key)?'<p>No qualifying records in this published snapshot.</p>':'')+'<ul>'+rows.filter(r=>r.group===key).map(r=>'<li data-calendar-town="'+esc(r.town)+'"><a href="/businesses/'+r.id+'/">'+esc(r.name)+'</a> — '+esc(r.town)+' · '+(r.status==='coming_soon'?'Coming soon':'Announced')+(r.target?' · <time datetime="'+esc(r.target)+'">'+esc(r.target)+'</time> · <a href="'+esc(r.targetSource)+'" rel="noopener noreferrer">Target date source</a>':' · Date TBD')+' · Source checked '+esc(r.checked||'unknown')+' · <a href="'+esc(r.source)+'" rel="noopener noreferrer">Source</a> · <button type="button" data-watch-business="'+esc(r.id)+'" aria-pressed="false">Watch business</button></li>').join('')+'</ul></section>').join('')+'<p><a href="/business-discovery/">Business discovery</a> · <a href="/saved/#business-watchlist">My business watchlist</a></p><script src="/my-towns.js" defer></script><script src="/opening-calendar.js" defer></script><script src="/business-watchlist.js" defer></script>';
}
