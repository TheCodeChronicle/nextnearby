import {townPulse,pulseBody} from './town-pulse.mjs';
// Local search pages derive only from this build's published records.
import {readFileSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {communityMetrics,communityReport} from './community-intelligence.mjs';
export function localGuides({towns,records,renderCard,projectDetails,projectRows,developments,extraRoutes,esc,json,page,base}){
 const guides=[],groups=new Map(),titles=new Set(),descriptions=new Set();
 const stages=['coming_soon','announced','approved','under_review','proposed'];
 const label={coming_soon:'Coming soon',announced:'Announced',approved:'Approved',under_review:'Under review',proposed:'Proposed'};
 const updates=new Map();
 const events=JSON.parse(readFileSync('docs/updates/events.json','utf8'));
 const milestoneData=JSON.parse(readFileSync('docs/search/milestones.json','utf8'));
 for(const event of events){
  if(/^\d{4}-\d{2}-\d{2}$/.test(event.date)&&(!updates.has(event.id)||event.date>updates.get(event.id)))updates.set(event.id,event.date);
 }
 const count=(n,s)=>n+' '+s+(n===1?'':'s');
 const list=xs=>xs.length<2?xs.join(''):xs.slice(0,-1).join(', ')+' and '+xs.at(-1);
 const link=(slug,text)=>'<a href="/'+slug+'/">'+esc(text)+'</a>';
 const styles='<style>.nn-community{margin:16px 0 22px;padding:16px;border:1px solid var(--line);border-radius:16px;overflow-wrap:anywhere}.nn-community h2{margin-top:0}.nn-community-metrics{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,145px),1fr));gap:10px}.nn-community-metrics div{padding:12px;border:1px solid var(--line);border-radius:10px}.nn-community-metrics dt{font-size:.85rem}.nn-community-metrics dd{font-size:1.45rem;font-weight:750;margin:4px 0 0}.nn-community-scroll{overflow:auto;max-width:100%}.nn-community table{border-collapse:collapse;width:100%;font-size:.85rem}.nn-community th,.nn-community td{text-align:left;padding:8px;border-bottom:1px solid var(--line);white-space:nowrap}.nn-local{margin:16px 0 22px;padding:16px;border:1px solid var(--line);border-radius:16px;background:var(--surface);color:var(--ink);overflow-wrap:anywhere}.nn-local h2{margin:0;font-size:1.12rem}.nn-local ul{margin:10px 0;padding:0;list-style:none}.nn-local li{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px;align-items:center;border-top:1px solid var(--line);padding:10px 0}.nn-local small{color:var(--mute);font-size:.82rem}.nn-local a{color:var(--brand);font-weight:650}.nn-local p{margin:6px 0;font-size:.9rem}.nn-local li:last-child{padding-bottom:0}@media(max-width:520px){.nn-local li{grid-template-columns:minmax(0,1fr);gap:3px}}</style>';
 for(const [id,town] of Object.entries(towns).sort((a,b)=>a[1].localeCompare(b[1]))){
  const file=join('docs',id,'index.html');
  let html=readFileSync(file,'utf8');
  const local=projectRows.filter(r=>r.slug===id);
  const intelligence=communityReport(communityMetrics(local,milestoneData.months,events,id,milestoneData.as_of),esc);
  const parts=new Intl.DateTimeFormat('en-US',{timeZone:'America/New_York',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new Date());
  const today=['year','month','day'].map(k=>parts.find(p=>p.type===k).value).join('-');
  const pulse=pulseBody(townPulse({slug:id,town,records,events,today}),esc,renderCard);
  const detail=local.filter(r=>projectDetails.has(r.id)).sort((a,b)=>(updates.get(b.id)||'').localeCompare(updates.get(a.id)||'')||a.name.localeCompare(b.name));
  const businesses=records.filter(r=>r.place===town);
  const upcoming=businesses.filter(r=>stages.includes(r.status)).sort((a,b)=>stages.indexOf(a.status)-stages.indexOf(b.status));
  const dev=developments.filter(r=>r.place===town);
  const topics=[['business','commercial'],['homes','housing'],['other','other']].map(([k,n])=>[local.filter(r=>r.group===k).length,n]).filter(([n])=>n).map(([n,name])=>n+' '+name);
  const mix=list(topics);
  const focus=upcoming.length?'Businesses & Development':'Development Projects';
  const title=town+', NC '+focus+' | NextNearby';
  const feature=upcoming.find(r=>r.label.length<=45);
  const desc='Explore '+count(local.length,'development record')+' in '+town+', NC'+(feature?'. Read updates on '+feature.label:'')+'. Review sources and project stages.';
  if(titles.has(title)||descriptions.has(desc))throw Error('Local metadata collision '+id);
  titles.add(title);descriptions.add(desc);
  const summary='The '+town+' tracker covers '+count(local.length,'project')+(mix?' ('+mix+')':'')+'.';
  const lead=esc(summary)+(feature?' '+link('businesses/'+feature.id,feature.label)+' is listed as '+esc(label[feature.status].toLowerCase())+'.':'');
  const highlights=[];
  const add=(slug,name,stage)=>highlights.push({slug,name,stage});
  if(dev.length)add(dev[0].route,dev[0].label,'Development update');
  const chosen=new Set();
  for(const r of detail){
   if(highlights.length===3)break;
   if(chosen.has(r.group))continue;
   chosen.add(r.group);
   add(projectDetails.get(r.id),r.name,r.stage+(updates.has(r.id)?' · Record updated '+updates.get(r.id):''));
  }
  const businessOnly=!highlights.length&&upcoming.length>0;
  if(businessOnly)for(const r of upcoming.slice(0,2))add('businesses/'+r.id,r.label,label[r.status]);
  const browse=[link('local','Compare towns'),'<a href="/updates/?days=30&amp;town='+esc(id)+'">Recent local updates</a>'];
  if(detail.length)browse.unshift(link('project-index/'+id,'Browse '+count(detail.length,'project page')));
  if(extraRoutes.has('businesses/locations/'+id))browse.unshift(link('businesses/locations/'+id,'Business directory'));
  const block='<section class="nn-local" aria-labelledby="local-highlights"><h2 id="local-highlights">'+esc(highlights.length?'Local records to explore':'Explore '+town)+'</h2>'+
    (businessOnly&&renderCard?'<div class="nn-cards">'+upcoming.slice(0,2).map(renderCard).join('')+'</div>':highlights.length?'<ul>'+highlights.map(x=>'<li>'+link(x.slug,x.name)+'<small>'+esc(x.stage)+'</small></li>').join('')+'</ul>':'')+
    '<p>'+browse.join(' · ')+'</p><small>Record dates reflect tracker updates. A proposal or approval does not confirm an opening.</small></section>';
  const graph={'@context':'https://schema.org','@type':'CollectionPage',url:base+'/'+id+'/',name:title,description:desc,inLanguage:'en-US',isPartOf:{'@type':'WebSite',name:'NextNearby',url:base+'/'},about:{'@type':'Place',name:town+', North Carolina'}};
  if(highlights.length)graph.mainEntity={'@type':'ItemList',itemListElement:highlights.map((x,i)=>({'@type':'ListItem',position:i+1,name:x.name,url:base+'/'+x.slug+'/'}))};
  if(!html.includes('class="nn-local"')){
   html=html.replace(/<title>.*?<\/title>/i,()=>'<title>'+esc(title)+'</title>')
    .replace(/<meta name="description"[^>]*>/i,()=>'<meta name="description" content="'+esc(desc)+'">')
    .replace(/<p class="lede">.*?<\/p>/i,()=>'<p class="lede">'+lead+'</p>')
    .replace('</head>',()=>styles+'<meta property="og:description" content="'+esc(desc)+'"><script type="application/ld+json">'+json(graph)+'</script></head>')
    .replace('</header>',()=>'</header>'+block+pulse+intelligence);
   if(!html.includes('class="nn-local"')||!html.includes(esc(title)))throw Error('Missing local template '+id);
   writeFileSync(file,html);
  }
  const first=town[0].toUpperCase();
  if(!groups.has(first))groups.set(first,[]);
  const links=browse.filter(x=>!x.includes('href="/local/"'));
  groups.get(first).push('<article data-guide="'+id+'" data-projects="'+local.length+'" data-listings="'+businesses.length+'"><h3>'+link(id,town)+'</h3><p>'+esc(count(local.length,'project')+' · '+count(businesses.length,'business listing'))+'</p>'+(links.length?'<p>'+links.join(' · ')+'</p>':'')+'</article>');
  guides.push({slug:id,projects:local.length,detailPages:detail.length,businesses:businesses.length,highlights:highlights.length});
 }
 const letters=[...groups.keys()];
 const body='<section class="hero"><p class="eyebrow">NORTH CAROLINA</p><h1>Compare development by town</h1><p>Explore '+guides.length+' town and city guides. Counts reflect NextNearby coverage. Business listings can overlap with projects, and project pages cover only records with sufficient source details.</p><p>'+link('counties','Browse all 100 counties')+' · '+link('map','Explore the map')+'</p></section>'+
 '<style>.nn-tools{display:flex;gap:12px;flex-wrap:wrap;padding:16px 0}.nn-tools label{flex:1 1 180px;min-width:0}.nn-tools input,.nn-tools select{display:block;width:100%;min-width:0;box-sizing:border-box;padding:12px;border-radius:10px;border:1px solid var(--line,#9ba9a7);font:16px system-ui;background:var(--panel,#fff);color:inherit}#guide-directory [hidden],.nn-tools[hidden]{display:none!important}#guide-directory article{min-width:0;overflow-wrap:anywhere}#guide-directory h3{margin-top:0}#guide-directory h2{scroll-margin-top:85px}</style>'+
 '<div class="nn-tools" hidden><label>Find a town<input id="guide-find" type="search" autocomplete="off" placeholder="Town or city"></label><label>Order by<select id="guide-sort"><option value="name">Town name</option><option value="projects">Most project records</option><option value="listings">Most business listings</option></select></label></div><div id="guide-directory"><p id="guide-count" role="status"></p><div class="grid" id="guide-results" hidden></div><div id="guide-alpha">'+
 '<nav aria-label="Town initials" style="display:flex;flex-wrap:wrap;gap:6px">'+letters.map(c=>'<a href="#town-'+c+'" style="min-width:40px;padding:10px;text-align:center;border:1px solid currentColor;border-radius:9px">'+c+'</a>').join('')+'</nav>'+
 letters.map(c=>'<section><h2 id="town-'+c+'">'+c+'</h2><div class="grid">'+groups.get(c).join('')+'</div></section>').join('')+'</div></div><script src="/local-guides.js" defer></script>';
 page('local','North Carolina Development by Town | NextNearby','Compare North Carolina town guides, business listings and municipal projects. Browse local sources, approval stages and town maps.',body,[['Home',base+'/'],['Town guides',base+'/local/']]);
 extraRoutes.add('local');
 return {towns:guides.length,withHighlights:guides.filter(g=>g.highlights>0).length,withoutHighlights:guides.filter(g=>!g.highlights).map(g=>g.slug)};
}
