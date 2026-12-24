// Only explicit registry associations qualify. Never infer occupancy from an address.
export function centerPages({registry,views,page,extraRoutes,base,esc,indexList}){
 const groups=new Map();
 const root='centers';
 const crumbs=[['Home',base+'/'],['Shopping centers',base+'/centers/']];
 for(const row of registry.values()){
  if(!row.center || !views.has(row.id))continue;
  const label=row.center+' in '+row.town;
  const slug=label.toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'');
  if(!slug)throw Error('Empty center route');
  if(!groups.has(slug))groups.set(slug,{label,rows:[]});
  const group=groups.get(slug);
  if(group.label!==label)throw Error('Center slug collision '+slug);
  group.rows.push(row);
 }
 if(!groups.size)throw Error('Missing center associations');
 const links=[];
 for(const [slug,{label,rows}] of [...groups].sort()){
  const route=root+'/'+slug;
  const title=esc(label);
  links.push('<li><a href="/'+route+'/">'+title+'</a> · '+rows.length+' recorded</li>');
  let body='<section class="hero"><p class="eyebrow">Commercial development</p><h1>'+title+'</h1><p>Selected records only. A missing tenant does not establish a vacancy. Review each source before planning a visit.</p></section>';
  for(const [heading,items] of [
   ['Listed as open',rows.filter(r=>r.status==='open')],
   ['Plans and announcements',rows.filter(r=>r.status!=='open' && ['announced','coming_soon','proposed'].includes(r.status))],
   ['Other records',rows.filter(r=>!['open','announced','coming_soon','proposed'].includes(r.status))]
  ])if(items.length)body+='<h2>'+heading+'</h2>'+indexList(items);
  body+='<nav><a href="/centers/">All centers</a> · <a href="/opening-calendar/">Opening calendar</a> · <a href="/report-update/">Report a correction</a></nav>';
  page(route,label+', NC | Tenant updates | NextNearby','Explore businesses and proposed tenants recorded at '+label+', NC. Review individual evidence and opening status.',body,[...crumbs,[label,base+'/'+route+'/']]);
  extraRoutes.add(route);
 }
 page(root,'Shopping centers and business parks in NC | NextNearby','Browse source-linked tenant updates for North Carolina shopping centers and business parks.',
  '<section class="hero"><h1>Shopping centers and business parks</h1><p>Each count covers only businesses tied to this site in our records. Districts may be listed separately.</p></section><article><ul>'+links.join('')+'</ul></article>',crumbs);
 extraRoutes.add(root);
 return [...groups].map(([slug,group])=>({route:root+'/'+slug,label:group.label,town:group.rows[0].town,ids:group.rows.map(r=>r.id)}));
}
