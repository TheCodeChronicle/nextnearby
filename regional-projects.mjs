// Explicit shared associations only; never infer town membership from free text.
export function sharedProjects(rows,towns){
 const seen=new Set(),out=[];
 for(const r of rows){
  if(!Object.hasOwn(r,"communities"))continue;
  if(!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(r.id||"")||seen.has(r.id))throw Error("Invalid or duplicate regional identity");
  if(!Array.isArray(r.communities)||new Set(r.communities).size!==r.communities.length||r.communities.length<2||r.communities.some(x=>!Object.hasOwn(towns,x)))throw Error("Invalid regional associations");
  const url=new URL(r.source);
  if(url.protocol!=="https:"||url.username||url.password)throw Error("Invalid regional evidence");
  if(!/^\d{4}-\d{2}-\d{2}$/.test(r.checked)||!r.name||!r.status||!r.details)throw Error("Incomplete regional record");
  seen.add(r.id);out.push(r);
 }
 return out;
}
export function sharedCard(r,towns,esc){
 return '<article id="'+esc(r.id)+'"><h2>'+esc(r.name)+'</h2><p>'+esc(r.area)+' · '+esc(r.status)+'</p><p>'+esc(r.details)+'</p><p>Associated communities: '+r.communities.map(slug=>'<a href="/'+esc(slug)+'/">'+esc(towns[slug])+'</a>').join(' · ')+'</p><p><a href="'+esc(r.source)+'" rel="noopener noreferrer">Source checked '+esc(r.checked)+'</a></p></article>';
}
