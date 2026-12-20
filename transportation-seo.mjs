// Crawlable county program pages, built solely from the validated published snapshot.
export function transportationPages(data,counties,esc){
 if(data.schema_version!==1||!Array.isArray(data.projects)||!data.projects.length||!/^\d{4}-\d{2}-\d{2}/.test(data.checked_at))throw Error("Invalid transportation snapshot");
 const seen=new Set(),groups=new Map(counties.map(c=>[c,[]]));
 for(const r of data.projects){
  if(typeof r.tip!=="string"||!r.tip||seen.has(r.tip))throw Error("Invalid or duplicate TIP");
  seen.add(r.tip);
  for(const k of ["counties","routes","descriptions","categories","years","conflicts"])if(!Array.isArray(r[k])||r[k].some(v=>typeof v!=="string"))throw Error("Invalid transportation field "+k);
  for(const c of new Set(r.counties)){
   if(c==="Statewide")continue;
   if(!groups.has(c))throw Error("Unknown county");
   groups.get(c).push(r);
  }
 }
 return [...groups].filter(([,rows])=>rows.length).map(([county,rows])=>{
  const slug=county.toLowerCase().replaceAll(" ","-");
  const route="transportation/"+slug;
  const source='<a href="https://www.ncdot.gov/initiatives-policies/Transportation/stip/Pages/default.aspx" rel="noopener noreferrer">Official NCDOT STIP program</a>';
  const body='<section class="hero"><h1>'+esc(county)+' County transportation projects</h1><p>'+rows.length+' distinct NCDOT program IDs associated with '+esc(county)+' County. Snapshot '+esc(data.checked_at.slice(0,10))+'. Program schedules are not confirmation of actual construction or completion.</p></section><p><a href="/counties/'+slug+'/">County development directory</a> · <a href="/transportation/?county='+encodeURIComponent(county)+'">Search and filter these projects</a> · '+source+'</p><div class="grid">'+rows.map(r=>'<article><h2>'+esc(r.tip)+' · '+esc(r.routes.join(" / ")||"Transportation project")+'</h2><p>'+esc(r.descriptions.join(" / ")||"Description not supplied")+'</p><p>Scheduled construction: '+esc(r.years.join(" / ")||"Not supplied")+'</p><p>Associated counties: '+esc(r.counties.join(", "))+'</p>'+(r.conflicts.length?'<p>Source differences require review: '+esc(r.conflicts.join(", "))+'</p>':'')+'</article>').join("")+'</div>';
  return {route,county,count:rows.length,title:county+" County NC Transportation Projects | NextNearby",description:"Browse "+rows.length+" NCDOT program listings in "+county+" County, NC, with project IDs, road descriptions and scheduled construction years.",body};
 });
}
