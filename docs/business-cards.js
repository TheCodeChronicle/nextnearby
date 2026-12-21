"use strict";
// Same escaped markup at publication time and in the saved and nearby views.
(function(){
 const paths={
  restaurants:"M4 3v5q0 3 3 3t3-3V3M7 3v18M19 21V3q-5 2-5 11h5",
  coffee:"M3 6h14v7a6 6 0 0 1-6 6H9a6 6 0 0 1-6-6zM17 8h2a3 3 0 0 1 0 6h-2M7 2v1m5-1v1M3 22h16",
  retail:"M5 7h14l2 14H3zM9 10V6a3 3 0 0 1 6 0v4",
  grocery:"M2 3h3l3 13h11l3-9H6M9 19a1 1 0 1 0 .1 0M18 19a1 1 0 1 0 .1 0",
  health:"M9 3h6v6h6v6h-6v6H9v-6H3V9h6z",
  fitness:"M2 10v4m3-7v10m3-8v6m0-3h8m0-3v6m3-8v10m3-7v4",
  entertainment:"M2 6h20v4a2 2 0 0 0 0 4v4H2v-4a2 2 0 0 0 0-4zM15 6v2m0 3v2m0 3v2",
  auto:"M3 17v-6l3-7h12l3 7v6zM3 11h18M6 17v3m12-3v3M6 14h2m8 0h2",
  hotels:"M3 4v16m18 0v-8H3m0 4h18M7 12V8h3v4m3 0V7h5l3 5",
  services:"M3 7h18v13H3zM9 7V4h6v3M3 12h18m-9-1v3",
  industrial:"M3 21V3h4v9l7-5v5l7-5v14zM7 17h1m4 0h1m4 0h1",
  store:"M3 10l2-6h14l2 6q-2 5-6 1-3 4-6 0-4 4-6-1M5 13v8h14v-8M10 21v-5h4v5",
  bookmark:"M6 4a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v17l-6-4-6 4z"
 };
 const status={open:"Reported open",coming_soon:"Coming soon",approved:"Approved",proposed:"Proposed",announced:"Announced",under_review:"Under review"};
 const esc=x=>String(x??"").replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;");
 const icon=k=>'<svg aria-hidden="true" viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"><path d="'+(Object.hasOwn(paths,k)?paths[k]:paths.store)+'"/></svg>';
 function link(url,title){
  try{const u=new URL(url);if(u.protocol==="https:"&&!u.username&&!u.password)return '<a href="'+esc(u.href)+'" rel="noopener noreferrer">'+title+'</a>'}catch{}
  return "";
 }
 function bookmark(r,project=false){
  return '<button type="button" class="nn-mark" data-watch-'+(project?'project':'business')+'="'+esc(r.id)+'" aria-label="Save '+esc(r.name)+'" aria-pressed="false">'+icon('bookmark')+'</button>';
 }
 function card(r,options={}){
  const project=options.project===true;
  if(typeof r.id!=="string"||!(project?/^[a-f0-9]{32}$/:/^[a-z0-9-]{1,150}$/).test(r.id))throw Error("Invalid listing ID");
  const url=project?'/search/#project='+r.id:'/businesses/'+r.id+'/';
  const state=project?r.stage:r.recent?'Recently opened':status[r.status]||'Status unavailable';
  const details=[];
  if(r.location)details.push(esc(r.location));
  if(r.state&&r.state!==state)details.push(esc(r.state));
  const evidence=link(r.openingSource,'Opening date evidence');
  const target=link(r.targetSource,'Target date evidence');
  if(r.status==='open')details.push(r.opened&&evidence?'Opening date '+esc(r.opened)+' · '+evidence:'Opening date unavailable');
  if(r.target&&target)details.push('Target '+esc(r.target)+' · unconfirmed · '+target);
  if(!project)details.push('Source checked '+esc(r.checked||'unknown')+(r.review?' · Review needed':''));
  if(!options.extra)details.push(link(r.source,'View source'));
  details.push('<a href="'+url+'">'+(project?'View project':'Full business record')+' →</a>');
  const filter=['calendar','discovery'].includes(options.filter)?' data-'+options.filter+'-town="'+esc(r.town)+'"':'';
  return '<article class="nn-card"'+filter+' data-nn-id="'+r.id+'" data-phase="'+esc(r.status)+'">'+
   '<div class="nn-head"><span class="nn-symbol">'+icon(r.category)+'</span><div><h3><a href="'+url+'">'+esc(r.name)+'</a></h3><div class="nn-town">'+esc([r.town,options.distance].filter(Boolean).join(' · '))+'</div></div>'+bookmark(r,project)+'</div>'+
   (options.context?'<div class="nn-context">'+esc(options.context)+'</div>':'')+
   '<details><summary><span class="nn-phase">'+esc(state)+'</span><span class="nn-more">Details</span></summary>'+
   '<div class="nn-facts">'+details.filter(Boolean).map(d=>'<div>'+d+'</div>').join('')+(options.extra||'')+'</div></details></article>';
 }
 const api={card,bookmark};
 if(typeof module!=="undefined")module.exports=api;
 else window.NNCards=api;
})();
