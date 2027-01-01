import {publishTownPairs} from './spanish-towns.mjs';
import {observationCounties} from './traffic/community-tips.mjs';
import {ground,badge,launches,enrich,lead,weekly,digestPanel} from './signals.mjs';
import {checkCountyPages} from './county-parity.mjs';
import {publishWilson,connectWilson} from './wilson-leads.mjs';
import {publishWayne,connectWayne} from './wayne-leads.mjs';
import {publishSpanish} from "./spanish-pages.mjs";
import {installLanguages,spanishIndex} from './bilingual.mjs';
import cards from './docs/business-cards.js';
import {supplementalHead,validatePreferred,headTags,metaTags,canonicals,isNoindex,recordSocial} from './seo-head.mjs';
import {performanceReport} from './performance-assets.mjs';
import {activeLocal,localEventsBody} from './local-events.mjs';
import {propertyRows,propertyBody} from './property-finder.mjs';
import {progressRows,progressBody} from './progress-tracker.mjs';
import {digestRows,digestBody} from './community-digest.mjs';
import {replacementRows,replacementBody} from './replacement-tracker.mjs';
import {calendarRows,calendarBody} from './opening-calendar.mjs';
import {discoveryRows,discoveryBody} from './business-discovery.mjs';
import {transportationPages} from './transportation-seo.mjs';
import {sharedProjects,sharedCard} from './regional-projects.mjs';
import {localGuides} from './local-guides.mjs';
import {businessEvidence,projectEvidence,durhamTownEvidence} from './evidence-intelligence.mjs';
import {businessSearchDescription,businessLocationContext} from './business-search-content.mjs';
import {contentReview} from './seo-content-review.mjs';
import {generatedGraph} from './seo-structured.mjs';
import {marketRows,marketPage} from './market-explorer.mjs';
import {projectTimeline} from './project-timeline.mjs';
import {readFileSync,writeFileSync,readdirSync,existsSync as hasTownFile} from 'node:fs';
import {join} from 'node:path';
import {execFileSync} from 'node:child_process';
import {hosting} from './hosting-config.mjs';
const deployment=hosting();
const base=deployment.publicOrigin;
function build(dir){
 for(const file of readdirSync(dir,{withFileTypes:true})){
  const path=join(dir,file.name);
  if(file.isDirectory()){build(path);continue}
  if(!/\.(html|css|js|xml|txt|json|webmanifest)$/.test(path))continue;
  const before=readFileSync(path,'utf8');
  const source=path==='docs/fuquay-varina/index.html'
    ?before.replaceAll('href="/common/modules/iCalendar/iCalendar.aspx?feed=calendar&amp;catID=14"','href="https://www.fuquay-varina.org/calendar.aspx"'):before;
  const after=source.replace("let base='https://nextnearby.onrender.com/';",()=>"let base='"+base+"/';").replaceAll('https://thecodechronicle.github.io/wake-watch/',base+'/')
    .replaceAll('https://nextnearby.onrender.com',base)
    .replaceAll('https://nextnearby-traffic.onrender.com',deployment.ownerOrigin)
    .replaceAll('/wake-watch/','/')
    .replaceAll("'https://thecodechronicle.github.io'","'"+base+"'")
    .replace(/\/\* legacy-start \*\/[\s\S]*?\/\* legacy-end \*\//g,'');
  if(after!==before)writeFileSync(path,after);
 }
}
// Regenerate the homepage from cached records if the publication snapshot predates NN-UI-03.
if(!readFileSync('docs/index.html','utf8').includes('data-design="premium-v5"')){
 execFileSync('python3',['rebuild_cached.py'],{stdio:'inherit'});
 if(!readFileSync('docs/index.html','utf8').includes('data-design="premium-v5"'))throw Error('Community homepage generation failed');
}
build('docs');
installLanguages();
publishWilson();
publishWayne();
// Install community feed after the municipal homepage has been regenerated.
{
 const file='docs/index.html',html=readFileSync(file,'utf8');
 if(!html.includes('id="community-feed"')){
 const modern=html.includes('id="nn-town-feed"');
 const marker=modern?'<section id="areas">':'<section class="business-preview">';
 if(!html.includes(marker))throw Error('Community feed homepage anchor missing');
 const feed="<section id=\"community-feed\" class=\"discovery\" aria-labelledby=\"community-heading\"><div class=\"section-head\"><h2 id=\"community-heading\">What’s changed near me</h2><a href=\"saved/#followed-towns\">Choose towns &rsaquo;</a></div><p class=\"muted\">Based on towns you follow on this device. No GPS required.</p><div class=\"community-controls\"><label for=\"community-scope\">Communities</label><select id=\"community-scope\"><option value=\"all\">All communities</option><option value=\"following\">My towns</option></select><label for=\"community-kind\">Development type</label><select id=\"community-kind\"><option value=\"\">All types</option><option value=\"business\">Business</option><option value=\"homes\">Housing</option><option value=\"other\">Other</option></select></div><p id=\"community-status\" role=\"status\">Loading recorded updates…</p><div id=\"community-results\" class=\"community-results\"></div><p><button type=\"button\" id=\"community-reviewed\" hidden>Mark updates reviewed</button> <a id=\"community-more\" href=\"updates/?days=30\">View all recorded updates &rsaquo;</a></p><div class=\"business-tiles\"><a href=\"businesses/coming-soon/\">Coming soon</a><a href=\"business-verification/\">Business opening records</a><a href=\"saved/#update-inbox\">Watchlist updates</a><a href=\"transportation/\">Transportation program</a></div><noscript><p><a href=\"updates/\">Browse development updates</a> or <a href=\"business-verification/\">business opening records</a>.</p></noscript></section><link rel=\"stylesheet\" href=\"community-feed.css\"><script src=\"community-feed.js\" defer></script>";
 const activity=modern?'<details class="mobile-home-panel nn-activity-panel"><summary>Community updates</summary>'+feed+'</details>':feed;
 writeFileSync(file,html.replace(marker,()=>activity+marker));
 }
}

writeFileSync('docs/robots.txt','User-agent: *\nAllow: /\nSitemap: '+base+'/sitemap.xml\n');
console.log('NextNearby published at',base);

// Render only approved public inventory. Never include applications or payment data.
const partners=JSON.parse(readFileSync('traffic/partners.json','utf8'));
const {towns,placements,founders}=partners;
if(founders.length>25||new Set(founders).size!==founders.length||founders.some(x=>!/^[a-z0-9-]+$/.test(x)))throw Error('Invalid founder roster');
const escapeHTML=s=>s.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('"','&quot;');
const active=new Set();
for(const p of placements){
 if(!Object.hasOwn(towns,p.town)||active.has(p.town)||!/^[a-z0-9-]{1,60}$/.test(p.id)||!p.name.trim()||p.name.length>90)throw Error('Invalid town placement');
 const url=new URL(p.url);
 if(url.protocol!=='https:'||url.username||url.password||url.search||url.hash)throw Error('Use clean HTTPS links');
 active.add(p.town);
}
if(new Set(placements.map(x=>x.id)).size!==placements.length)throw Error('Duplicate campaign');
function patch(path,needle,content){
 const html=readFileSync(path,'utf8');
 if(html.includes('data-nn-partner'))return;
 if(!html.includes(needle))throw Error(path);
 writeFileSync(path,html.replace(needle,()=>content+needle));
}
patch('docs/index.html','</footer>','<p data-nn-partner><a href="advertise/#claim">Claim a listing</a></p><p data-nn-tagline-notice>Community taglines are original NextNearby creations, not official municipal slogans or endorsements.</p>');
patch('docs/business-verification/index.html','</main>','<p data-nn-partner><a href="../advertise/#claim">Claim or correct a business listing for free</a></p>');
for(const [id,name] of Object.entries(towns)){
 const p=placements.find(x=>x.town===id);
 const ad=p?'<strong>Sponsored · '+escapeHTML(p.name)+'</strong><br><a data-campaign="'+p.id+'" rel="sponsored noopener noreferrer" href="'+escapeHTML(p.url)+'">Visit sponsor website ↗</a><br>':'';
 patch('docs/'+id+'/index.html','<footer','<aside data-nn-partner style="margin:24px auto;padding:18px;max-width:960px;border:1px solid #98bcb9;border-radius:16px;overflow-wrap:anywhere">'+ad+'<a href="../advertise/#'+id+'">Advertise in '+escapeHTML(name)+'</a></aside>');
}
const client='docs/advertise/partners.js';
writeFileSync(client,readFileSync(client,'utf8').replace('/*CONFIG*/null',()=>JSON.stringify(partners)));

// Scan internal anchors on the published town pages without contacting outside hosts.
{
 const fs=await import('node:fs');
 const {resolve,sep}=await import('node:path');
 const root=resolve('docs');
 const checks=[];
 for(const town of Object.keys(towns)){
  const html=readFileSync(join(root,town,'index.html'),'utf8');
  const seen=new Set(),broken=[];
  for(const [,href] of html.matchAll(/<a\b[^>]*?\bhref=["']([^"']+)["']/gi)){
   try{
    const url=new URL(href,base+'/'+town+'/');
    if(url.origin!==base||seen.has(url.pathname))continue;
    seen.add(url.pathname);
    const file=resolve(root,'.'+decodeURIComponent(url.pathname));
    if(file!==root&&!file.startsWith(root+sep))continue;
    if(!fs.existsSync(file)||fs.statSync(file).isDirectory()&&!fs.existsSync(join(file,'index.html')))broken.push(url.pathname);
   }catch{broken.push('Invalid link')}
  }
  const date=html.match(/Last checked ([A-Za-z]+ \d{1,2}, \d{4})/)?.[1];
  checks.push({town,checked:date||null,links:seen.size,broken:[...new Set(broken)]});
 }
 writeFileSync(join(root,'town-health.json'),JSON.stringify({built:new Date().toISOString(),checks}));
}

// SEO publishing: derive detail pages only from existing public, sourced records.
{
 const fs=await import('node:fs');
 const path=await import('node:path');
 const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
 const plain=s=>s.replace(/<[^>]*>/g,'').replace(/&amp;/g,'&').replace(/&quot;/g,'"').replace(/&#39;|&#x27;|&apos;/gi,"'").replace(/&nbsp;/g,' ').replace(/\s+/g,' ').trim();
 const json=x=>JSON.stringify(x).replaceAll('<','\\u003c');
 const publicUrl=p=>base+'/'+p;
 const dir='docs/business-verification/index.html';
 let source=readFileSync(dir,'utf8');
 const reportingAreas={...towns,...observationCounties};
 const confirm=(town,route)=>ground(Object.keys(reportingAreas).find(k=>reportingAreas[k]===town),route,esc,process.env.NN_TIP_PHOTOS==='1');
 const records=[],extraRoutes=new Set(),developments=[];
 const registryPath='docs/business-verification/registry.json';
 const registry=JSON.parse(readFileSync(registryPath,'utf8'));
 for(const row of [...registry.businesses,...registry.developments])row.status_history??=[];
 writeFileSync(registryPath,JSON.stringify(registry));
 const evidenceRegistry=new Map(registry.businesses.map(r=>[r.id,r]));
 const transitions=row=>row?.status_history.length?'<h2>Recorded status changes</h2><ul>'+row.status_history.slice(-10).reverse().map(e=>'<li>'+esc(e.previous_stage.replaceAll('_',' '))+' → '+esc(e.stage.replaceAll('_',' '))+' · '+esc(e.date)+'</li>').join('')+'</ul>':'';
 const evidenceDate=new Intl.DateTimeFormat('en-CA',{timeZone:'America/New_York',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new Date());
 const datePart=k=>evidenceDate.find(p=>p.type===k).value;
 const evidenceAsOf=datePart('year')+'-'+datePart('month')+'-'+datePart('day');
 const seen=new Set();
 function page(route,title,description,body,crumbs,record){
  const folder=join('docs',route);
  fs.mkdirSync(folder,{recursive:true});
  const target=join(folder,'index.html');
  if(fs.existsSync(target)&&!readFileSync(target,'utf8').includes('data-nn-seo-generated'))throw Error('SEO route conflict: '+route);
  const url=publicUrl(route+'/');
  const social=record?.stage?recordSocial({...record,url,image:publicUrl('nextnearby-touch-v2.png')}):null;
  if(social){title=social.title;description=social.description}
  const graph=generatedGraph({base,url,route,title,description,crumbs,record,collection:/class="hero"[\s\S]*<ul>/.test(body)&&!body.includes('<article>')||body.includes('class="nn-cards"')||route==='local'});
  writeFileSync(target,'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+esc(title)+'</title><meta name="description" content="'+esc(description)+'"><link rel="canonical" href="'+esc(url)+'"><meta property="og:locale" content="en_US">'+(social?social.tags:'<meta name="twitter:card" content="summary"><meta property="og:site_name" content="NextNearby"><meta property="og:type" content="website"><meta property="og:title" content="'+esc(title)+'"><meta property="og:description" content="'+esc(description)+'"><meta property="og:url" content="'+esc(url)+'">')+'<link rel="icon" href="/nextnearby-icon-v2.svg"><link rel="stylesheet" href="/premium.css"><link rel="stylesheet" href="/premium-explore.css"><script type="application/ld+json">'+json(graph)+'</script></head><body class="premium-explore" data-nn-seo-generated><div class="premium-shell"><header class="premium-header"><a class="wordmark" href="/">Next<span>Nearby</span>.</a></header><main><nav aria-label="Breadcrumb">'+crumbs.map(([n,l])=>'<a href="'+esc(l)+'">'+esc(n)+'</a>').join(' / ')+'</nav>'+body+'</main><footer><a href="/">Home</a> · <a href="/business-verification/">Business directory</a> · <a href="/counties/">Counties</a><p>Public records may be incomplete. Status is based on the cited source, not a guarantee of opening.</p></footer></div></body></html>');
 }
 source=source.replace(/<article\b([^>]*?)>([\s\S]*?)<\/article>/gi,(whole,attrs,body)=>{
  const id=attrs.match(/\bid="([a-z0-9-]+)"/)?.[1],town=attrs.match(/\bdata-town="([^"]+)"/)?.[1],status=attrs.match(/\bdata-status="([^"]+)"/)?.[1];
  const name=body.match(/<h2>([\s\S]*?)<\/h2>/i)?.[1];
  if(!id&&town&&!status&&name&&/href="https:\/\//.test(body)){
   const label=plain(name),place=plain(town);
   const slug=(place+'-'+label).normalize('NFKD').toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'');
   const route='developments/'+slug;
   if(extraRoutes.has(route))return whole;
   const paragraphs=[...body.matchAll(/<p\b[^>]*>([\s\S]*?)<\/p>/gi)].map(m=>'<p>'+esc(plain(m[1]))+'</p>').join('');
   const links=[...body.matchAll(/<a\b[^>]*href="(https:\/\/[^"]+)"[^>]*>([\s\S]*?)<\/a>/gi)].map(m=>'<li><a href="'+esc(m[1].replaceAll('&amp;','&'))+'" rel="noopener noreferrer">'+esc(plain(m[2]))+'</a></li>').join('');
   if(!paragraphs||!links)return whole;
   page(route,label+' — '+place+', NC | NextNearby','Read the sourced development update for '+label+' in '+place+', North Carolina.','<section class="hero"><h1>'+esc(label)+'</h1><p>'+esc(place)+', North Carolina</p></section><article><h2>Latest recorded project update</h2>'+paragraphs+'<h2>Sources</h2><ul>'+links+'</ul><p>Check the cited source for current status.</p></article><p><a href="/business-verification/#development-updates">Original development directory</a></p>'+transitions(registry.developments.find(d=>d.name===label&&d.town===place))+confirm(place,route),[['Home',base+'/'],['Developments',publicUrl('developments/')],[label,publicUrl(route+'/')]],{name:label,town:place});
   extraRoutes.add(route);developments.push({route,label,place});
   return whole.replace('</article>','<p><a href="/'+route+'/">Full development update &rarr;</a></p></article>');
  }
  if(!id||!town||!status||!name||!(/href="https:\/\//.test(body))||seen.has(id))return whole;
  seen.add(id);
  const locationDetail=placeName=>placeName==='Clayton'&&/^Dunkin[’']?$/i.test(plain(name))?plain(body.match(/<p>([\s\S]*?)<\/p>/i)?.[1]||'').split(' · ').at(-1):'';
  const place=plain(town),address=locationDetail(place);
  const label=plain(name)+(address?' — '+address:''),state=plain(body.match(/<strong>([\s\S]*?)<\/strong>/i)?.[1]||status);
  const evidence=evidenceRegistry.get(id);
  const desc=businessSearchDescription({label,place,state,evidence});
  const context=businessLocationContext(evidence,esc);
  const townId=Object.keys(towns).find(k=>towns[k]===place);
  const route='businesses/'+id;
  // Reuse only known text and HTTPS source links, not arbitrary embedded HTML.
  const paragraphs=[...body.matchAll(/<p\b[^>]*>([\s\S]*?)<\/p>/gi)].map(m=>'<p>'+esc(plain(m[1]))+'</p>').join('');
  const links=[...body.matchAll(/<a\b[^>]*href="(https:\/\/[^"]+)"[^>]*>([\s\S]*?)<\/a>/gi)].map(m=>'<li><a href="'+esc(m[1].replaceAll('&amp;','&'))+'" rel="noopener noreferrer">'+esc(plain(m[2]))+'</a></li>').join('');
  page(route,label+' in '+place+', NC | NextNearby',desc,'<section class="hero"><p class="eyebrow">BUSINESS DEVELOPMENT RECORD</p><h1>'+esc(label)+'</h1><p>'+esc(place)+', North Carolina</p>'+context+'</section><article><h2>Latest recorded status</h2><p><strong>'+esc(state)+'</strong></p>'+paragraphs+businessEvidence(evidenceRegistry.get(id),evidenceAsOf,esc)+'<h2>Sources</h2><ul>'+links+'</ul><p>Check the original source for the latest status. A proposal, approval or announcement does not guarantee an opening.</p></article><p><a href="/business-verification/#'+id+'">Original business listing</a>'+(townId?' · <a href="/'+townId+'/">More developments in '+esc(place)+'</a>':'')+'</p>',[['Home',base+'/'],['Businesses',publicUrl('businesses/')],[label,publicUrl(route+'/')]],{name:label,town:place,stage:status==='open'?'Reported open':status.replaceAll('_',' '),summary:desc,checked:evidence?.verified});
  records.push({id,label,place,state,status});
  return whole.replace('</article>','<p><a data-nn-detail href="/'+route+'/">Full business record &rarr;</a></p></article>');
 });
 // Prepare one evidence-checked model for static and interactive cards.
 const discovery=discoveryRows([...evidenceRegistry.values()],records,evidenceAsOf);
 const calendar=calendarRows([...evidenceRegistry.values()],records,evidenceAsOf);
 const dates=new Map(calendar.map(r=>[r.id,r]));
 const entries=new Map(discovery.map(r=>[r.id,r]));
 const types=JSON.parse(readFileSync('docs/business-verification/categories.json','utf8'));
 const views=new Map(records.map(r=>{
  const d=entries.get(r.id),c=dates.get(r.id),original=evidenceRegistry.get(r.id);
  return [r.id,{...d,name:r.label,id:r.id,town:r.place,state:r.state,status:r.status,
   location:original?.location,category:types[r.id]?.[0],recent:d?.group==='recent',
   target:c?.target,targetSource:c?.targetSource}];
 }));
 writeFileSync('docs/business-cards.json',JSON.stringify([...views.values()]));
 const renderCard=r=>cards.card(views.get(r.id));
 source=source.replace('class="grid" id="directory"','class="grid nn-cards" id="directory"')
 .replace(/<article\b([^>]*?)>([\s\S]*?)<\/article>/gi,(whole,attrs,body)=>{
  const row=views.get(attrs.match(/\bid="([a-z0-9-]+)"/)?.[1]);
  if(!row)return whole;
  // Keep existing local map links, secondary sources and field notes.
  const extra=body.replace(/<strong>[\s\S]*?<\/b>/,'').replace(/<p><a data-nn-detail[^]*?<\/p>/,'');
  return cards.card({...row,location:null,state:null},{extra}).replace('<article ',()=>'<article'+attrs+' ').replace('<h3>','<h2>').replace('</h3>','</h2>');
 });
 source=source.replace('const article=add(openingResults,"article",""),card=item.card;',`
   if(item.card.classList.contains("nn-card")){
    const copy=item.card.cloneNode(true);
    copy.removeAttribute("id");copy.hidden=false;
    openingResults.classList.add("nn-cards");
    const facts=copy.querySelector(".nn-facts");
    add(facts,"p",item.last&&item.last<today?"Past target · recheck needed: "+item.label:item.order===999999?item.label:"Unconfirmed target: "+item.label);
    const jump=add(facts,"a","View directory entry");
    jump.href="#"+item.card.id;
    jump.onclick=()=>{status.value="coming_soon";filter(true)};
    openingResults.append(copy);
    continue;
   }
   const article=add(openingResults,"article",""),card=item.card;`);
 writeFileSync(dir,source);
 const listing=records.sort((a,b)=>a.place.localeCompare(b.place)||a.label.localeCompare(b.label)).map(renderCard).join('');
 page('businesses','North Carolina Business Openings & Development Records | NextNearby','Browse sourced business announcements, proposals, approvals and reported openings across North Carolina.','<section class="hero"><h1>Business opening and development records</h1><p>Browse '+records.length+' source-linked records. Check each listing for its status and verification date.</p></section>'+launches(records.map(r=>evidenceRegistry.get(r.id)),evidenceAsOf,esc)+'<div class="nn-cards">'+listing+'</div><p><a href="/business-verification/">Filter the full business directory</a></p>',[['Home',base+'/'],['Businesses',publicUrl('businesses/')]]);
 // Install business watch buttons on generated detail pages and a separate saved-business panel.
 for(const r of records){
  const file='docs/businesses/'+r.id+'/index.html',html=readFileSync(file,'utf8');
  writeFileSync(file,html.replace('</main>',transitions(evidenceRegistry.get(r.id))+badge(evidenceRegistry.get(r.id),esc)+confirm(r.place,'businesses/'+r.id)+'<p>'+cards.bookmark(views.get(r.id))+' · <a href="/saved/#business-watchlist">My business watchlist</a></p><script src="/business-watchlist.js" defer></script></main>'));
 }
 {
  const file='docs/saved/index.html',html=readFileSync(file,'utf8');
  if(!html.includes('id="business-watchlist"'))writeFileSync(file,html.replace('</main>','<section id="business-watchlist"><h2>My business watchlist</h2><p>Follow individual businesses. Your list stays in this browser and is separate from saved projects and their backups.</p><p id="business-watchlist-status" role="status">Loading business records…</p><div class="nn-cards" id="business-watchlist-results"></div><p><a href="/business-discovery/">Discover businesses to watch</a></p></section><script src="/business-watchlist.js" defer></script></main>'));
 }
 page('opening-calendar','Upcoming Business Openings Calendar | NextNearby','Follow announced and coming-soon businesses in North Carolina, with documented target dates when available.',calendarBody(calendar.map(r=>({...views.get(r.id),...r})),esc),[['Home',base+'/'],['Opening calendar',publicUrl('opening-calendar/')]]);
 extraRoutes.add('opening-calendar');
 const localItems=activeLocal(JSON.parse(readFileSync('local-events-reviewed.json','utf8')),evidenceAsOf,towns);
 page('local-events','Local Events and Deals | NextNearby','Browse reviewed community events, merchant promotions and municipal meeting links in North Carolina.',localEventsBody(localItems,towns,esc),[['Home',base+'/'],['Local events and deals',publicUrl('local-events/')]]);
 extraRoutes.add('local-events');
 // NN-WEB-01: public information and trust pages.
 page('real-estate','Real Estate Intelligence | NextNearby','Research upcoming development and create free community development briefs for real estate professionals.',"<section class=\"hero\"><p class=\"eyebrow\">NEXTNEARBY / REAL ESTATE INTELLIGENCE</p><h1>Know what’s coming.</h1><p>Research public development records for buyers, sellers, builders and real estate professionals.</p></section><article class=\"nn-trust-article\"><h2>Community development brief</h2><p>Choose a community to create a printable snapshot of published development records. Counts are records, not unique projects or housing units. Coverage varies; no record is not evidence of no development.</p><label for=\"re-town\">Community</label><select id=\"re-town\"><option value=\"\">Choose a community</option></select><label for=\"re-compare\">Compare with</label><select id=\"re-compare\"><option value=\"\">Choose a community</option></select><details id=\"studio\"><summary>Social Media Studio</summary><label for=\"studio-record\">Create a local update</label><select id=\"studio-record\" style=\"width:100%\"><option value=\"\">Choose a record</option></select><p>Illustration only. Check the source before sharing.</p><a id=\"studio-source\" hidden rel=\"noopener noreferrer\">View source</a><canvas role=\"img\" width=\"1080\" height=\"1080\" style=\"width:min(100%,460px);height:auto\" hidden id=\"studio-image\"></canvas><button hidden id=\"studio-save\">Save PNG</button><button hidden id=\"studio-share\">Share image</button></details><p id=\"re-status\" role=\"status\">Loading public records…</p><div id=\"re-report\" hidden><h2 id=\"re-title\"></h2><div id=\"re-counts\"></div><h3>Reported project progress</h3><div id=\"re-stages\"></div><h3>Development records</h3><div id=\"re-projects\"></div><button type=\"button\" id=\"re-print\">Print / save PDF</button></div><h2>Professional research tools</h2><p><a href=\"/search/#intel\">Compare community development activity</a> · <a href=\"/search/#watches\">Save a search</a> · <a href=\"/map/\">Explore the development map</a> · <a href=\"/updates/\">Recent changes</a> · <a href=\"/source-health/\">Check source coverage</a></p><p>Use objective development facts and independently verify the original sources before advising clients. This tool does not assess property values, predict returns, rank neighborhoods by residents, or recommend where someone should live. Existing public research remains free.</p></article><script type=\"module\" src=\"/real-estate/brief.mjs\"></script>",[['Home',base+'/'],['Real Estate Intelligence',publicUrl('real-estate/')]]);
 extraRoutes.add('real-estate');
 const trustPages=[["about","About NextNearby","Learn how NextNearby helps people discover local development and upcoming businesses in North Carolina.","<h2>Our purpose</h2><p>NextNearby brings together public information about proposed developments, construction, business announcements and local changes so residents can better understand what may be coming to their communities.</p><h2>Independent local discovery</h2><p>We are an independent information service, not a government agency or official permitting authority. Coverage varies by community and source availability.</p><h2>Explore and participate</h2><p>Browse <a href='/counties/'>North Carolina counties</a>, explore the <a href='/map/'>development map</a> or <a href='/report-update/'>share a public-source update</a>. Read our <a href='/editorial-standards/'>editorial standards</a> to understand how records are presented.</p>"],["contact","Contact NextNearby","Find the appropriate NextNearby contact channel for public development updates, advertising and privacy inquiries.","<h2>Corrections and community updates</h2><p>Use our <a href='/report-update/'>local update form</a> to submit a correction, opening or development report with a public source link.</p><h2>Advertising and partnerships</h2><p>Visit <a href='/advertise/'>Advertise With Us</a> for sponsorship and business inquiries.</p><h2>Privacy inquiries</h2><p>For privacy requests, use the contact address on our <a href='/privacy/#contact'>Privacy Policy</a>.</p><p>For general questions about the service, please consult our <a href='/faq/'>FAQ</a>. Do not submit confidential or sensitive personal information.</p>"],["terms","Terms of Use","Read the terms and information limitations for using the NextNearby public development directory.","<p><strong>Version 1.1 · December 20, 2026</strong></p><p>NextNearby is free to browse. Development information is not guaranteed. These terms explain responsible use and the limitations of our information.</p><nav aria-label=\"Terms table of contents\" class=\"nn-terms-toc\"><h2>Contents</h2><ol><li><a href=\"#terms-1\">About NextNearby</a></li><li><a href=\"#terms-2\">Using the website</a></li><li><a href=\"#terms-3\">Accuracy and opening dates</a></li><li><a href=\"#terms-4\">Intellectual property and public records</a></li><li><a href=\"#terms-5\">Commercial reuse and automated access</a></li><li><a href=\"#terms-6\">Community reports and corrections</a></li><li><a href=\"#terms-7\">Advertising and editorial independence</a></li><li><a href=\"#terms-8\">Accounts and optional paid services</a></li><li><a href=\"#terms-9\">Privacy and location</a></li><li><a href=\"#terms-10\">Third-party websites</a></li><li><a href=\"#terms-11\">Availability and security</a></li><li><a href=\"#terms-12\">Disclaimers and limitations</a></li><li><a href=\"#terms-13\">Changes and applicable law</a></li><li><a href=\"#terms-14\">Contact</a></li></ol></nav><section id=\"terms-1\" class=\"nn-terms-section\"><h2>1. About NextNearby</h2><p>NextNearby is an independent information and discovery service for local developments, business openings and community changes. It is not a government agency, permitting authority, real estate brokerage or official representative of any listed organization. Inclusion of a business or project does not imply endorsement or affiliation.</p></section><section id=\"terms-2\" class=\"nn-terms-section\"><h2>2. Using the website</h2><p>These terms describe the conditions for using NextNearby. You may browse, search, save and share links to public information for lawful purposes. You must not interfere with the service, attempt unauthorized access, submit malicious or knowingly false information, impersonate others or violate applicable rights. Where a separate agreement is needed, it will be presented for acceptance.</p></section><section id=\"terms-3\" class=\"nn-terms-section\"><h2>3. Accuracy and opening dates</h2><p>Information is based on available sources and may be incomplete, inaccurate or outdated. Proposals, permits, approvals, construction and announcements do not guarantee that a development will proceed or a business will open. Opening dates, tenant names, maps and distances may change or be approximate. Verify important information with the relevant business, developer or public authority. NextNearby does not provide professional advice.</p></section><section id=\"terms-4\" class=\"nn-terms-section\"><h2>4. Intellectual property and public records</h2><p>NextNearby reserves applicable rights in its original branding, software, designs, written descriptions, analysis, graphics and original selection and arrangement of information, to the extent owned or licensed by NextNearby. Public facts, public-domain records and third-party materials remain subject to their respective rights. Nothing in these terms prevents lawful independent research, sharing links, fair use or other legally permitted uses.</p></section><section id=\"terms-5\" class=\"nn-terms-section\"><h2>5. Commercial reuse and automated access</h2><p>Unless permitted by law or separately authorized, users may not commercially redistribute protected NextNearby content, reproduce substantial portions of its original work, or misrepresent that work as their own. Automated access must not circumvent security controls, obtain restricted information, or materially disrupt the service. Commercial access to proprietary reports, datasets or APIs may be subject to a separate license. Authorized search indexing remains permitted.</p></section><section id=\"terms-6\" class=\"nn-terms-section\"><h2>6. Community reports and corrections</h2><p>Submit only relevant public-source information that you have the right to share. Do not submit confidential documents, private personal information, credentials or knowingly misleading claims. By submitting material, you permit NextNearby to review, edit and publish it for operating the service, without transferring your ownership. Reports are reviewed and are not automatically published. NextNearby may correct or remove information as appropriate. Use the <a href='/report-update/'>local update form</a> for corrections.</p></section><section id=\"terms-7\" class=\"nn-terms-section\"><h2>7. Advertising and editorial independence</h2><p>NextNearby may display clearly identified advertising and sponsored placements. Sponsorship does not establish that a development is approved or a business is opening. Paid placements are not independent verification, and transactions with advertisers are subject to their own conditions.</p></section><section id=\"terms-8\" class=\"nn-terms-section\"><h2>8. Accounts and optional paid services</h2><p>If account features are available, protect your credentials and provide accurate registration information. Public browsing does not create a payment obligation. If paid services are introduced, pricing, recurring billing, cancellation, refund conditions and other material terms will be disclosed before purchase. Any required authorization will be obtained separately. Nothing here waives mandatory consumer rights.</p></section><section id=\"terms-9\" class=\"nn-terms-section\"><h2>9. Privacy and location</h2><p>The <a href='/privacy/'>Privacy Policy</a> describes data practices, and <a href='/privacy/#preferences'>Cookie Preferences</a> provides available analytics controls. These terms do not authorize optional data collection or replace required consent. Nearby discovery can use browser location permission or a manual town selection.</p></section><section id=\"terms-10\" class=\"nn-terms-section\"><h2>10. Third-party websites</h2><p>Links to public records, maps, businesses and other websites are provided for convenience. NextNearby does not control those services or their information, availability or privacy practices.</p></section><section id=\"terms-11\" class=\"nn-terms-section\"><h2>11. Availability and security</h2><p>Features and information may change, and the service may be temporarily unavailable. NextNearby may take reasonable measures to prevent abuse and protect its systems, including restricting access for security threats or material misuse. Any paid-service changes remain subject to applicable agreements and law.</p></section><section id=\"terms-12\" class=\"nn-terms-section\"><h2>12. Disclaimers and limitations</h2><p>To the extent permitted by applicable law, NextNearby is provided as available without guarantees of accuracy, completeness or uninterrupted availability. Users should independently verify information before significant decisions. To the extent legally permitted, NextNearby is not liable for indirect or consequential losses resulting from reliance on its information or third-party services. Nothing in these terms excludes liability or consumer protections that cannot lawfully be excluded.</p></section><section id=\"terms-13\" class=\"nn-terms-section\"><h2>13. Changes and applicable law</h2><p>These terms may be updated, with the revised version and date displayed here. Material changes will be communicated where required. North Carolina and applicable United States federal law govern to the extent permitted, without depriving users of mandatory legal protections. If any provision is unenforceable, the remaining provisions continue to apply to the extent permitted.</p></section><section id=\"terms-14\" class=\"nn-terms-section\"><h2>14. Contact</h2><p>For corrections, business inquiries, copyright concerns or questions about these terms, see the available channels on the <a href='/contact/'>Contact page</a>. Privacy inquiries can be directed through the <a href='/privacy/#contact'>Privacy Policy</a>.</p></section><p>NextNearby — All applicable rights reserved.</p>"],["disclaimer","Information Disclaimer","Understand the limitations of development announcements, public records and opening estimates.","<h2>Development status is not a guarantee</h2><p>A proposal, rezoning, permit, announcement or construction record does not establish that a business will open. Timelines, tenants and project details may change.</p><h2>Maps and geographic coverage</h2><p>Map locations and distances may be approximate. Not every development has a usable location or a publicly available record.</p><h2>Verify important decisions</h2><p>Contact the relevant municipality, developer or business for authoritative information. NextNearby is not a substitute for professional advice or official public records.</p><p>See <a href='/data-sources/'>Data Sources</a> and <a href='/report-update/'>Report a Local Update</a>.</p>"],["faq","Frequently Asked Questions","Answers to common questions about NextNearby, project statuses, coverage and saved towns.","<h2>Is NextNearby an official government website?</h2><p>No. It is an independent directory of publicly reported local developments.</p><h2>Does an approved project mean a business is opening?</h2><p>No. Approval, construction and confirmed openings are different stages.</p><h2>Why is my town missing information?</h2><p>Public source availability and research coverage differ. See <a href='/source-health/'>source coverage</a> or submit a public-source update.</p><h2>Can I follow my towns?</h2><p>Yes. Use <a href='/saved/#followed-towns'>My Towns</a> to manage followed communities on this browser.</p><h2>Does nearby discovery require GPS?</h2><p>No. <a href='/nearby/'>Coming Around Me</a> also supports choosing a town. Location permission is optional.</p><h2>How can I change privacy preferences?</h2><p>Visit <a href='/privacy/#preferences'>Cookie Preferences</a>.</p>"],["data-sources","Data Sources","Learn about the municipal and public information sources used by NextNearby.","<h2>Public records</h2><p>Sources can include municipal planning agendas, meeting documents, development applications, public maps, permits and official announcements.</p><h2>Business information</h2><p>Business announcements and other public sources may supplement municipal records. Review each listing's cited source and status.</p><h2>Coverage and limitations</h2><p>Source availability is not uniform across North Carolina. See the <a href='/source-health/'>source coverage report</a> for documented coverage and limitations.</p><p>Read our <a href='/editorial-standards/'>Editorial Standards</a>.</p>"],["editorial-standards","Editorial Standards","Understand NextNearby's approach to sources, status labels, corrections and sponsorship.","<h2>Evidence and transparency</h2><p>Our goal is to connect published development information to identifiable public sources and distinguish proposals from confirmed openings. Source dates and availability matter.</p><h2>Corrections</h2><p>Community tips are submitted for review, not automatically published. Provide public evidence through <a href='/report-update/'>Report a Local Update</a>.</p><h2>Commercial independence</h2><p>Sponsored placements are labeled. Payment does not establish a project's status or replace source evidence.</p><h2>Limitations</h2><p>Records may be incomplete or inaccurate. Review the original source before making decisions.</p>"],["accessibility","Accessibility Statement","Learn about NextNearby accessibility goals and how to raise accessibility issues.","<h2>Our approach</h2><p>NextNearby aims to make local development information usable across screen sizes and input methods. We work toward readable contrast, meaningful headings, keyboard navigation and accessible controls.</p><h2>Known limitations</h2><p>Interactive maps, external source documents and some older pages may present accessibility barriers. We have not completed an independent accessibility conformance audit.</p><h2>Feedback</h2><p>See our <a href='/contact/'>contact page</a> for available channels. For public-record corrections use <a href='/report-update/'>Report a Local Update</a>.</p>"]];
 for(const [route,title,description,body] of trustPages){page(route,title+' | NextNearby',description,'<section class="hero"><p class="eyebrow">NEXTNEARBY / INFORMATION</p><h1>'+esc(title)+'</h1><p>'+esc(description)+'</p></section><article class="nn-trust-article">'+body+'</article>',[['Home',base+'/'],[title,publicUrl(route+'/')]]);extraRoutes.add(route);}
 page('report-update','Report a Local Update | NextNearby','Submit a public source-backed business or development tip for private review.', '<section class="hero"><h1>Report a local update</h1><p>Share public business or development information for manual review. Reports are private and never automatically published.</p></section><form id="community-tip-form"><label for="tip-town">Community</label><select required id="tip-town" name="town"><option value="">Choose community</option>'+Object.entries(towns).sort((a,b)=>a[1].localeCompare(b[1])).map(([id,name])=>'<option value="'+esc(id)+'">'+esc(name)+'</option>').join('')+'</select><label for="tip-kind">Report type</label><select id="tip-kind" name="kind" required><option value="announcement">Business announcement</option><option value="opening">Business opening</option><option value="closure">Closure</option><option value="construction">Construction</option><option value="replacement">Tenant replacement</option><option value="correction">Correction</option><option value="event">Community event</option><option value="offer">Merchant promotion</option></select><label for="tip-subject">Business, project or public event name</label><input id="tip-subject" name="subject" maxlength="160" required><label for="tip-source">Public HTTPS source URL</label><input id="tip-source" name="source" type="url" maxlength="1000" required><div hidden><label>Leave blank<input name="website" tabindex="-1" autocomplete="off"></label></div><p>Do not include names of private individuals, personal contact information, private addresses, login links or confidential documents. Use only public source links.</p><button type="submit" disabled id="tip-send">Submit for review</button><p id="tip-status" role="status"></p></form><noscript>JavaScript is required for secure submission.</noscript><script src="/community-tip.js" defer></script>',[['Home',base+'/'],['Report an update',publicUrl('report-update/')]]);
 extraRoutes.add('report-update');
 for(const file of ['docs/index.html','docs/local-events/index.html']){const html=readFileSync(file,'utf8');if(!html.includes('href="/report-update/"'))writeFileSync(file,html.replace('</main>','<p><a href="/report-update/">Report a local update</a></p></main>'));}

 for(const file of ['docs/index.html','docs/opening-calendar/index.html','docs/saved/index.html']){
 const html=readFileSync(file,'utf8');if(!html.includes('href="/local-events/"'))writeFileSync(file,html.replace('</main>','<p><a href="/local-events/">Local events and deals</a></p></main>'));
 }

 for(const file of ['docs/index.html','docs/businesses/index.html','docs/saved/index.html']){
  const html=readFileSync(file,'utf8');
  if(!html.includes('href="/opening-calendar/"'))writeFileSync(file,html.replace('</main>','<p><a href="/centers/">Shopping centers and business parks</a></p><p><a href="/opening-calendar/">Upcoming business openings calendar</a></p></main>'));
 }
 page('business-discovery','Discover New Businesses in North Carolina | NextNearby','Browse reported open, upcoming and announced businesses with source verification dates and community filters.',discoveryBody(discovery.map(r=>views.get(r.id)),esc),[['Home',base+'/'],['Business discovery',publicUrl('business-discovery/')]]);
 extraRoutes.add('business-discovery');
 {const file='docs/business-discovery/index.html',html=readFileSync(file,'utf8');if(!html.includes('href="/report-update/"'))writeFileSync(file,html.replace('</main>','<p><a href="/report-update/">Report a local update</a></p></main>'));}
 const replacements=replacementRows(JSON.parse(readFileSync('docs/business-verification/registry.json','utf8')),records,developments);
 writeFileSync('docs/community-replacements.json',JSON.stringify(replacements));
 page('replacements','What’s Replacing It? North Carolina Business Changes | NextNearby','Explore reviewed tenant transitions, announced replacements and unconfirmed redevelopment leads.',replacementBody(replacements,esc),[['Home',base+'/'],['Replacement tracker',publicUrl('replacements/')]]);
 extraRoutes.add('replacements');
 const digest=digestRows(JSON.parse(readFileSync('docs/updates/events.json','utf8')),evidenceAsOf,30);
 page('community-digest','My Community Digest | NextNearby','Catch up on recent recorded local development changes and filter by followed communities.',digestBody(digest,esc),[['Home',base+'/'],['Community digest',publicUrl('community-digest/')]]);
 extraRoutes.add('community-digest');
 for(const file of ['docs/index.html','docs/saved/index.html','docs/updates/index.html']){
 const html=readFileSync(file,'utf8');if(!html.includes('href="/community-digest/"'))writeFileSync(file,html.replace('</main>','<p><a href="/community-digest/">My Community Digest</a></p></main>'));
 }

 for(const file of ['docs/index.html','docs/business-discovery/index.html','docs/businesses/index.html']){
 const html=readFileSync(file,'utf8');if(!html.includes('href="/replacements/"'))writeFileSync(file,html.replace('</main>','<p><a href="/replacements/">What’s replacing it? Track business replacements</a></p></main>'));
 }

 {const file='docs/business-discovery/index.html',html=readFileSync(file,'utf8');writeFileSync(file,html.replace('</main>','<p><a href="/opening-calendar/">Upcoming business openings calendar</a></p></main>'));}
 for(const file of ['docs/index.html','docs/businesses/index.html','docs/business-verification/index.html']){
  const html=readFileSync(file,'utf8');
  if(!html.includes('href="/business-discovery/"'))writeFileSync(file,html.replace('</main>','<p><a href="/business-discovery/">Discover new businesses by community and opening evidence</a></p></main>'));
 }
 const {centerPages}=await import('./center-pages.mjs');
 const indexList=items=>'<div class="nn-cards">'+items.map(renderCard).join('')+'</div>';
 const centerGroups=centerPages({registry:evidenceRegistry,views,page,extraRoutes,base,esc,indexList});
 // Link each center from its explicitly associated business records and local guide.
 const centersByTown=new Map();
 function addCenterLinks(file,links,heading){
  let html=readFileSync(file,'utf8');
  html=html.replace(/<nav data-nn-center-links="true"[\s\S]*?<\/nav>/g,'');
  const block='<nav data-nn-center-links="true" aria-label="'+esc(heading)+'"><h2>'+esc(heading)+'</h2><ul>'+links.map(c=>'<li><a href="/'+esc(c.route)+'/">'+esc(c.label)+'</a></li>').join('')+'</ul></nav>';
  const marker=html.includes('</main>')?'</main>':'<footer';
  if(!html.includes(marker))throw Error('Missing center navigation target '+file);
  writeFileSync(file,html.replace(marker,()=>block+marker));
 }
 const townIdentity=JSON.parse(readFileSync('town-identity.json','utf8')).towns;
 const municipalSnapshot=JSON.parse(readFileSync('nc-municipalities.json','utf8'));
 const municipalByName=new Map(Object.values(municipalSnapshot.municipalities).map(row=>[row[0],row]));
 const centersByBusiness=new Map();
 for(const center of centerGroups){
  if(!centersByTown.has(center.town))centersByTown.set(center.town,[]);
  centersByTown.get(center.town).push(center);
  for(const id of center.ids){
   if(!centersByBusiness.has(id))centersByBusiness.set(id,[]);
   centersByBusiness.get(id).push(center);
  }
 }
 for(const [id,links] of centersByBusiness){
  const file=join('docs','businesses',id,'index.html');
  if(fs.existsSync(file))addCenterLinks(file,links,'Shopping center or business park');
 }
 for(const [id,name] of Object.entries(towns)){
  const links=centersByTown.get(name),file=join('docs',id,'index.html');
  if(!fs.existsSync(file))continue;
  let html=readFileSync(file,'utf8');
  if(!/class="premium-town"/.test(html))continue;
  html=html.replace(/<!-- nn-town-local-start -->[\s\S]*?<!-- nn-town-local-end -->/g,'');
  const local=calendar.filter(r=>r.town===name);
  const centerCards=(links||[]).map(c=>{
   const tenants=c.ids.map(id=>views.get(id)).filter(Boolean);
   return '<article class="nn-town-local-card"><h3><a href="/'+esc(c.route)+'/">'+esc(c.label)+'</a></h3><p>'+tenants.length+' recorded businesses · '+tenants.filter(r=>r.status==='open').length+' listed as open</p><ul>'+tenants.slice(0,5).map(r=>'<li class="nn-town-tenant"><a href="/businesses/'+esc(r.id)+'/">'+esc(r.name)+'</a> · '+esc(r.state||r.status)+'</li>').join('')+'</ul><a href="/'+esc(c.route)+'/">All recorded tenants</a></article>';
  }).join('');
  const dateCards=local.slice(0,8).map(r=>'<article class="nn-town-local-card"><h3><a href="/businesses/'+esc(r.id)+'/">'+esc(r.name)+'</a></h3><p>'+esc(r.target?(r.group==='past'?'Past target — confirm: ':'Reported target: ')+r.target:'Opening date not published')+'</p><a href="'+esc(r.targetSource||r.source)+'">View source</a></article>').join('');
  const section='<!-- nn-town-local-start --><section id="town-centers" class="nn-town-local"><h2>Shopping centers &amp; business parks</h2><p>Recorded tenants only; missing listings do not establish vacancies.</p><div class="nn-town-local-grid">'+(centerCards||'<p>No associated centers in this snapshot.</p>')+'</div><p><a href="/centers/">Browse all centers</a></p></section><section id="town-calendar" class="nn-town-local"><h2>Upcoming business openings</h2><p>Reported targets may change. A past target is not proof of opening.</p><div class="nn-town-local-grid">'+(dateCards||'<p>No qualifying opening announcements in this snapshot.</p>')+'</div><p><a href="/opening-calendar/?town='+encodeURIComponent(name)+'">Full town opening calendar</a></p></section><!-- nn-town-local-end -->';
  const identity=townIdentity[id];
  html=html.replace(/<!-- nn-town-identity-start -->[\s\S]*?<!-- nn-town-identity-end -->/g,'');
  if(identity){
   const slogan=identity.editorialTagline?'<p class="nn-town-tagline">'+esc(identity.editorialTagline)+'</p>':'';
   const history=identity.history&&identity.historySource?'<details class="nn-town-story"><summary>The story behind the tagline</summary><p>'+esc(identity.history)+'</p><a href="'+esc(identity.historySource)+'">Explore local history</a><small class="nn-town-tagline-credit">An original NextNearby tagline, not an official municipal slogan or endorsement.</small></details>':'';
   const context=identity.regionalHighlight?'Regional landmark':identity.registerEntry?.includes(' vicinity)')?'Nearby landmark':'Historic site';
   const prefix=identity.registerEntry?'<span>'+context+'</span> · ':'';
   const resources=[identity.website?'<a href="'+esc(identity.website)+'">Official town website</a>':'',identity.highlight&&identity.highlightSource?prefix+'<a href="'+esc(identity.highlightSource)+'">'+esc(identity.highlight)+(identity.registerEntry?' (PDF)':'')+'</a>':''].filter(Boolean).join(' · ');
   const identityBlock='<!-- nn-town-identity-start --><div class="nn-town-identity">'+slogan+history+(resources?'<p class="nn-town-resources">'+resources+'</p>':'')+'</div><!-- nn-town-identity-end -->';
   html=html.replace(/(<h1\b[^>]*>[\s\S]*?<\/h1>)/,(_,heading)=>heading+identityBlock);
  }
  const municipal=municipalByName.get(name);
  let about='';
  if(municipal){
   const [municipalName,,population,counties]=municipal;
   const countyLinks=counties.map(county=>'<a href="/counties/'+esc(county.toLowerCase().replaceAll(' ','-'))+'/">'+esc(county)+'</a>').join(' · ');
   const related=Object.entries(towns).filter(([otherId,otherName])=>otherId!==id&&municipalByName.get(otherName)?.[3].some(c=>counties.includes(c))&&fs.existsSync(join('docs',otherId,'index.html'))).sort((a,b)=>a[1].localeCompare(b[1]));
   about='<section id="town-about" class="nn-town-local"><h2>About '+esc(municipalName)+'</h2><div class="nn-town-local-grid"><article class="nn-town-local-card"><h3>Population estimate</h3><p><strong>'+Number(population).toLocaleString('en-US')+'</strong> residents · '+esc(municipalSnapshot.vintage)+'</p><a href="'+esc(municipalSnapshot.source)+'">NC state population estimate</a></article><article class="nn-town-local-card"><h3>County coverage</h3><p>'+countyLinks+'</p><a href="'+esc(municipalSnapshot.primary_source)+'">County association source</a></article></div><h3>Other communities in the same counties</h3><p>'+ (related.length?related.map(([slug,label])=>'<a href="/'+esc(slug)+'/">'+esc(label)+'</a>').join(' · '):'No other supported town pages in this snapshot.')+'</p><p>Development records may be incomplete. <a href="/source-health/">Source coverage</a> · <a href="/report-update/">Report a correction</a></p></section>';
  }
  if(html.includes('<footer'))writeFileSync(file,html.replace('<footer',()=>section.replace('<!-- nn-town-local-end -->',()=>about+'<!-- nn-town-local-end -->')+'<footer'));
 }
 if(developments.length){
  page('developments','North Carolina Development Updates | NextNearby','Explore source-linked updates on housing, commercial and public development projects in North Carolina.','<section class="hero"><h1>Development updates</h1><p>Browse recorded updates and review the original sources.</p></section><ul>'+developments.map(r=>'<li><a href="/'+r.route+'/">'+esc(r.label)+'</a> — '+esc(r.place)+'</li>').join('')+'</ul>',[['Home',base+'/'],['Developments',publicUrl('developments/')]]);
  extraRoutes.add('developments');
 }
 const groups=[['coming-soon','Coming soon',records.filter(r=>r.status==='coming_soon')],['reported-open','Reported open',records.filter(r=>r.status==='open')],['proposed','Proposed businesses',records.filter(r=>r.status==='proposed')],['announced','Announced businesses',records.filter(r=>r.status==='announced')]];
 for(const [slug,title,items] of groups){
  if(items.length<3)continue;
  const route='businesses/'+slug;
  page(route,title+' in North Carolina | NextNearby','Browse '+title.toLowerCase()+' from the NextNearby source-linked business directory.','<section class="hero"><h1>'+esc(title)+' in North Carolina</h1><p>'+items.length+' recorded listings. Status and timing may change; check each cited source.</p></section>'+indexList(items),[['Home',base+'/'],['Businesses',publicUrl('businesses/')],[title,publicUrl(route+'/')]]);
  extraRoutes.add(route);
 }
 for(const [id,name] of Object.entries(towns)){
  const items=records.filter(r=>r.place===name);
  if(items.length<3)continue;
  const route='businesses/locations/'+id;
  page(route,'New businesses in '+name+', NC | NextNearby','Explore '+items.length+' source-linked business records in '+name+', including reported openings and proposed developments.','<section class="hero"><h1>New businesses in '+esc(name)+', NC</h1><p>Recorded proposals, announcements, approvals and openings. Check the individual source and status.</p></section>'+indexList(items)+'<p><a href="/'+id+'/">Explore all local developments</a></p>',[['Home',base+'/'],['Businesses',publicUrl('businesses/')],[name,publicUrl(route+'/')]]);
  extraRoutes.add(route);
  // Distinct status-specific search intent, only where the town has sufficient records.
  const localStatusLinks=[];
  for(const [statusSlug,statusTitle,statusItems] of groups){
   const local=statusItems.filter(r=>r.place===name);
   if(local.length<3)continue;
   const localRoute=route+'/'+statusSlug;
   const heading=(statusSlug==='coming-soon'?'Businesses coming soon':statusSlug==='reported-open'?'Reported open businesses':statusTitle)+' in '+name+', NC';
   page(localRoute,heading+' | NextNearby','Browse '+local.length+' source-linked '+statusTitle.toLowerCase()+' business records in '+name+', North Carolina. Check reported status and evidence.','<section class="hero"><h1>'+esc(heading)+'</h1><p>'+local.length+' matching business records. Status may change; verify each cited source. Announcements do not guarantee opening dates.</p></section>'+indexList(local)+'<p><a href="/'+route+'/">All business records in '+esc(name)+'</a></p><p><a href="/businesses/'+statusSlug+'/">Statewide '+esc(statusTitle.toLowerCase())+' records</a></p>',[['Home',base+'/'],['Businesses',publicUrl('businesses/')],[name,publicUrl(route+'/')],[statusTitle,publicUrl(localRoute+'/')]]);
   extraRoutes.add(localRoute);localStatusLinks.push([localRoute,heading]);
  }
  if(localStatusLinks.length){
   const localFile=join('docs',route,'index.html');
   const localHtml=readFileSync(localFile,'utf8');
   writeFileSync(localFile,localHtml.replace('</main>',()=>'<nav aria-label="Local business status"><h2>Explore by business status</h2><ul>'+localStatusLinks.map(([url,label])=>'<li><a href="/'+esc(url)+'/">'+esc(label)+'</a></li>').join('')+'</ul></nav></main>'));
  }
  for(const record of items){
   const detail=join('docs','businesses',record.id,'index.html');
   const more=items.filter(r=>r.id!==record.id).slice(0,3);
   const nav='<nav aria-label="More in this town"><h2><a href="/'+route+'/">More businesses in '+esc(name)+'</a></h2>'+indexList(more)+'</nav>';
   writeFileSync(detail,readFileSync(detail,'utf8').replace('</main>',()=>nav+'</main>'));
  }
  const file=join('docs',id,'index.html'),html=readFileSync(file,'utf8');
  if(!html.includes('data-nn-local-businesses'))writeFileSync(file,html.replace(/<footer\b/i,'<p data-nn-local-businesses><a href="/'+route+'/">Browse business opening records in '+esc(name)+'</a></p><footer'));
 }

 // Static category landing pages from the same public index used by Search.
 const projectRows=JSON.parse(readFileSync('docs/search/projects.json','utf8'));
 const durhamFile='docs/durham/index.html';
 if(hasTownFile(durhamFile)){
  const enrichedTown=durhamTownEvidence(readFileSync(durhamFile,'utf8'),projectRows);
  writeFileSync(durhamFile,enrichedTown);
  console.log('Durham agenda cards:',enrichedTown.split('data-nn-durham-agenda').length-1);
 }
 const timelineData=JSON.parse(readFileSync('docs/search/milestones.json','utf8'));
 const observedHistory=JSON.parse(readFileSync('docs/updates/history.json','utf8'));
 const summaries=JSON.parse(readFileSync('signal-review.json','utf8'));
 for(const r of projectRows)Object.assign(r,enrich(r,observedHistory,timelineData.months,evidenceAsOf));
 writeFileSync('docs/search/projects.json',JSON.stringify(projectRows));
 const categories=[['housing','Housing developments','homes'],['commercial','Business and commercial developments','business'],['municipal','Other municipal developments','other'],['restaurants','Restaurant development records','restaurants'],['coffee','Coffee shops and bakeries','coffee'],['grocery','Grocery store development records','grocery'],['retail','Retail and shopping developments','retail'],['health','Healthcare developments','health'],['fitness','Fitness developments','fitness'],['hotels','Hotel developments','hotels'],['auto','Automotive developments','auto'],['services','Local service developments','services'],['industrial','Industrial and office developments','industrial'],['entertainment','Entertainment developments','entertainment']];
 const projectHubs=[];

 // Detail-page quality gate: only sourced, nontrivial public municipal records.
 const projectDetails=new Map(),projectNames=new Map(),detailRoutes=new Set();
 const normalizeName=v=>v.toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();
 for(const r of projectRows){
  if(typeof r.name!=='string'||typeof r.town!=='string')continue;
  const k=normalizeName(r.town)+'|'+normalizeName(r.name);
  projectNames.set(k,(projectNames.get(k)||0)+1);
 }
 for(const r of projectRows){
  if(typeof r.name!=='string'||typeof r.town!=='string'||typeof r.description!=='string'||!r.stage||!r.name.trim()||!r.town.trim()||r.description.trim().length<100||!validSource(r.record_source)||!/^[a-f0-9]{32}$/.test(r.id))continue;
  if(projectNames.get(normalizeName(r.town)+'|'+normalizeName(r.name))!==1)continue;
  if(r.date_conflict)continue;
  if(records.some(b=>normalizeName(b.place)===normalizeName(r.town)&&normalizeName(b.label)===normalizeName(r.name)))continue;
  const route='project/'+r.id;
  const summary=String(r.plain_summary||r.description||'').trim();
  const preview=summary&&!summary.toLowerCase().startsWith(r.name.toLowerCase())?r.name+' — '+summary:summary;
  const groupLabel={homes:'Housing',business:'Commercial',other:'Other municipal development'}[r.group]||'Municipal development';
  const opening=r.opening?'<p><strong>Business opening information:</strong> '+esc(r.opening)+'</p>':'';
  const openingLink=validSource(r.opening_source)?'<li><a href="'+esc(r.opening_source)+'" rel="noopener noreferrer">Opening report source</a></li>':'';
  const location=towns[r.slug]?'<a href="/'+r.slug+'/">More local development records</a>':'<a href="/counties/">Browse county directories</a>';
  const category={homes:'housing',business:'commercial',other:'municipal'}[r.group];
  page(route,r.name+' — '+r.town+', NC | NextNearby','Read the reported '+groupLabel.toLowerCase()+' project status and source for '+r.name+' in '+r.town+', North Carolina.','<section class="hero"><p class="eyebrow">MUNICIPAL DEVELOPMENT RECORD</p>'+lead(r,summaries[r.id],esc)+'<h1>'+esc(r.name)+'</h1><p>'+esc(r.town)+(r.county?' · '+esc(r.county)+' County':'')+', North Carolina</p></section><div class="nn-project-workspace"><article class="nn-project-main"><h2>Project description</h2><p data-nn-description>'+esc(r.description)+'</p>'+opening+projectTimeline(r.id,timelineData.months,observedHistory,{asOf:timelineData.as_of,esc})+projectEvidence(r,esc)+confirm(r.town,route)+'</article><aside class="nn-project-sidebar" aria-label="Project status and sources"><article><h2>Reported project progress</h2><p class="nn-project-stage"><strong>'+esc(r.stage)+'</strong></p><p>'+esc(groupLabel)+'</p><h2>Sources</h2><ul><li><a href="'+esc(r.record_source)+'" rel="noopener noreferrer">Original public record</a></li>'+openingLink+'</ul><p>Public records may change or describe the same project. Approval does not mean construction has started or a business has opened.</p><div class="nn-project-actions">'+location+'<a href="/search/#project='+r.id+'">View in development search</a></div></article></aside></div>',[['Home',base+'/'],['Project categories',publicUrl('projects/')],[r.name,publicUrl(route+'/')]],{name:r.name,town:r.town,stage:r.stage,summary:preview,checked:r.checked_date});
  projectDetails.set(r.id,route);detailRoutes.add(route);extraRoutes.add(route);
 }
 writeFileSync('docs/community-record-links.json',JSON.stringify({projects:Object.fromEntries(projectDetails),businesses:Object.fromEntries(records.map(r=>[r.id,'businesses/'+r.id]))}));
 writeFileSync('docs/updates/town-signals.json',JSON.stringify(weekly(projectRows,projectDetails,evidenceAsOf)));
 const savedPath='docs/saved/index.html',savedView=readFileSync(savedPath,'utf8');
 if(!savedView.includes('id="nn-weekly"'))writeFileSync(savedPath,savedView.replace('</main>',digestPanel+'</main>'));
 // Enrich only the deployment copy, leaving the observation archive unchanged.
 const updateFile='docs/updates/events.json';
 const updateProjects=new Map(projectRows.map(p=>[p.id,p]));
 const enriched=JSON.parse(readFileSync(updateFile,'utf8')).map(event=>{
  const project=updateProjects.get(event.id);
  if(!project||event.slug!==project.slug)return event;
  return {...event,detail:projectDetails.has(event.id),
   ...(validSource(project.record_source)?{source:project.record_source}:{})};
 });
 writeFileSync(updateFile,JSON.stringify(enriched));
 const {radarRows,radarBody}=await import('./radar.mjs');
 const signals=radarRows(projectRows,enriched,evidenceAsOf);
 page('radar','North Carolina Development Radar | NextNearby','Find recent local permit, proposal and hearing records with links to the original sources.',radarBody(signals,projectDetails,esc),[['Home',base+'/'],['Development radar',publicUrl('radar/')]]);
 extraRoutes.add('radar');
 const openingCards=[];
 for(const [slug,town] of Object.entries(towns)){
  const candidates=records.filter(x=>x.place===town&&['coming_soon','announced'].includes(x.status));
  const pick=candidates.find(x=>x.status==='coming_soon')||candidates[0];
  if(pick)openingCards.push({slug,town,name:pick.label,status:pick.status,id:pick.id});
 }
 writeFileSync('docs/updates/opening-cards.json',JSON.stringify(openingCards));
 const progress=progressRows(projectRows,timelineData.months,observedHistory,projectDetails,timelineData.as_of);
 page('progress','Development Progress Tracker | NextNearby','Browse documented municipal development milestones and observed project status changes.',progressBody(progress,esc),[['Home',base+'/'],['Progress tracker',publicUrl('progress/')]]);
 extraRoutes.add('progress');
 for(const file of ['docs/index.html','docs/updates/index.html','docs/saved/index.html']){
 const html=readFileSync(file,'utf8');if(!html.includes('href="/progress/"'))writeFileSync(file,html.replace('</main>','<p><a href="/progress/">Development progress tracker</a></p></main>'));
 }
 const propertyCandidates=propertyRows(projectRows,projectDetails);
 page('commercial-properties','Commercial Property Finder | NextNearby','Discover source-linked commercial development sites and property research candidates in North Carolina.',propertyBody(propertyCandidates,esc),[['Home',base+'/'],['Commercial properties',publicUrl('commercial-properties/')]]);
 extraRoutes.add('commercial-properties');
 {const file='docs/index.html',html=readFileSync(file,'utf8');if(!html.includes('href="/commercial-properties/"'))writeFileSync(file,html.replace('</main>','<p><a href="/commercial-properties/">Commercial Property Finder</a></p></main>'));}
 console.log('Commercial property candidates: '+propertyCandidates.length);
 console.log('SEO project details: '+detailRoutes.size+' eligible individual records; '+(projectRows.length-detailRoutes.size)+' retained in existing search only');

 function validSource(value){try{const u=new URL(value);return u.protocol==='https:'&&!u.username&&!u.password}catch{return false}}
 function projectCards(rows){
  const groupLabel={homes:'Housing',business:'Commercial',other:'Other development'};
  return '<div class="grid nn-development-grid">'+rows.map(r=>{
   const route=projectDetails.get(r.id);
   const stage=String(r.stage||'Status unknown');
   const status=['approved','completed','under construction','proposed','under review'].includes(stage.toLowerCase())?stage.toLowerCase().replaceAll(' ','-'):'unknown';
   return '<article class="nn-development-card" data-stage="'+esc(status)+'"><p class="nn-development-kind">'+esc(groupLabel[r.group]||'Development')+'</p><h2>'+(route?'<a href="/'+esc(route)+'/">'+esc(r.name)+'</a>':esc(r.name))+'</h2><p class="nn-development-town">'+esc(r.town)+'</p><p class="nn-development-status">'+esc(stage)+'</p>'+
    (r.date_conflict?'<p class="muted">Milestone dates conflict in the source record; timeline unconfirmed.</p>':'')+
    (r.opening?'<p>'+esc(r.opening)+'</p>':'')+
    '<details class="nn-development-evidence"><summary>Project details &amp; sources</summary><p data-nn-description>'+esc(r.description||'See the source for details.')+'</p><p><a href="'+esc(r.record_source)+'" rel="noopener noreferrer">Original public record</a>'+(towns[r.slug]?' · <a href="/'+esc(r.slug)+'/">Town records</a>':'')+'</p></details>'+
    (route?'<a class="nn-development-cta" href="/'+esc(route)+'/">View development <span aria-hidden="true">→</span></a>':'')+'</article>';
  }).join('')+'</div>';
 }
 for(const [slug,label,key] of categories){
  const matched=projectRows.filter(r=>r.name&&r.town&&r.description&&validSource(r.record_source)&&(['homes','business','other'].includes(key)?r.group===key:Array.isArray(r.business_categories)&&r.business_categories.includes(key)));
  if(matched.length<3)continue;
  const route='projects/'+slug;
  const grouped=new Map();
  for(const r of matched){if(!grouped.has(r.slug))grouped.set(r.slug,[]);grouped.get(r.slug).push(r)}
  const localHubs=[];
  for(const [id,rows] of grouped){
   if(!towns[id]||rows.length<3)continue;
   const name=towns[id],localRoute=route+'/'+id;
   page(localRoute,label+' in '+name+', NC | NextNearby','Browse source-linked '+label.toLowerCase()+' in '+name+', North Carolina. Review reported project stages and original records.','<section class="hero"><h1>'+esc(label)+' in '+esc(name)+'</h1><p>'+rows.length+' matching municipal records. Categories are discovery tags; a project is not proof of a business opening. Records may overlap.</p></section>'+projectCards(rows)+'<p><a href="/'+id+'/">All developments in '+esc(name)+'</a></p>',[['Home',base+'/'],['Project categories',publicUrl('projects/')],[label,publicUrl(route+'/')],[name,publicUrl(localRoute+'/')]]);
   extraRoutes.add(localRoute);localHubs.push([name,localRoute,rows.length]);
  }
  const localLinks=localHubs.sort((a,b)=>a[0].localeCompare(b[0])).map(([n,l,c])=>'<li><a href="/'+l+'/">'+esc(n)+'</a> — '+c+' records</li>').join('');
  // Large statewide groups use a sample and link to the full existing search interface.
  const filter=['homes','business','other'].includes(key)?'category='+key:'type='+key;
  page(route,label+' in North Carolina | NextNearby','Discover source-linked '+label.toLowerCase()+' across North Carolina, including recorded stages and municipal sources.','<section class="hero"><h1>'+esc(label)+' in North Carolina</h1><p>'+matched.length+' matching municipal records. Categories are discovery tags, not proof of tenants or openings. Records may overlap.</p></section>'+(localLinks?'<h2>Explore by town</h2><ul>'+localLinks+'</ul>':'')+'<h2>'+ (matched.length>40?'Selected records':'Matching records')+'</h2>'+projectCards(matched.slice(0,40))+'<p><a href="/search/?'+filter+'">Search all matching records</a></p>',[['Home',base+'/'],['Project categories',publicUrl('projects/')],[label,publicUrl(route+'/')]]);
  extraRoutes.add(route);projectHubs.push([label,route,matched.length]);
 }
 page('projects','North Carolina Development Project Categories | NextNearby','Explore municipal development records by housing, commercial, restaurant, retail, healthcare and other project categories.','<section class="hero"><h1>Explore development project categories</h1><p>Browse reported development activity by project type. Categories can overlap; records do not establish confirmed openings.</p></section><ul>'+projectHubs.map(([n,l,c])=>'<li><a href="/'+l+'/">'+esc(n)+'</a> — '+c+' records</li>').join('')+'</ul><p><a href="/search/">Search all municipal records</a></p>',[['Home',base+'/'],['Project categories',publicUrl('projects/')]]);
 extraRoutes.add('projects');
 // Dedicated per-location indexes ensure detail pages remain reachable even in large statewide groups.
 const byLocation=new Map();
 for(const r of projectRows){if(!projectDetails.has(r.id))continue;const key=r.slug;if(typeof key!=='string'||!/^[a-z0-9-]+$/.test(key))continue;if(!byLocation.has(key))byLocation.set(key,[]);byLocation.get(key).push(r)}
 const projectIndexes=[];
 for(const [id,rows] of byLocation){
  const label=towns[id]||rows[0].town;
  const route='project-index/'+id;
  page(route,'Development records in '+label+', NC | NextNearby','Browse '+rows.length+' individual source-linked municipal development records for '+label+', North Carolina.','<section class="hero"><h1>Development records in '+esc(label)+'</h1><p>'+rows.length+' records with individual project pages.</p></section>'+projectCards(rows.filter(r=>validSource(r.record_source)))+((rows.some(r=>!validSource(r.record_source)))?'<ul>'+rows.filter(r=>!validSource(r.record_source)).map(r=>'<li><a href="/'+projectDetails.get(r.id)+'/">'+esc(r.name)+'</a> — '+esc(r.stage)+'</li>').join('')+'</ul>':'')+'<p><a href="/search/">Search all records</a></p>',[['Home',base+'/'],['Project categories',publicUrl('projects/')],[label,publicUrl(route+'/')]]);
  spanishIndex({route,label,rows,page,base,esc,validSource});
  extraRoutes.add('es/'+route);
  extraRoutes.add(route);projectIndexes.push([label,route,rows.length]);
 }
 // Neighbouring records in the same published location, never a geographic proximity claim.
 function appendNav(route,title,links){
  if(!links.length)return;
  const target=join('docs',route,'index.html'),html=readFileSync(target,'utf8');
  const items=links.map(([slug,name])=>'<li><a href="/'+esc(slug)+'/">'+esc(name)+'</a></li>').join('');
  const block='<nav data-nn-discovery aria-label="'+esc(title)+'"><h2>'+esc(title)+'</h2><ul>'+items+'</ul></nav>';
  if(html.includes('data-nn-discovery '))return;
  const marker=html.includes('</main>')?'</main>':'<footer';
  if(!html.includes(marker))throw Error('No navigation target '+route);
  writeFileSync(target,html.replace(marker,()=>block+marker));
 }
 for(const [id,rows] of byLocation){
  const label=towns[id]||rows[0].town,index='project-index/'+id;
  const sections=categories.filter(([key])=>extraRoutes.has('projects/'+key+'/'+id)).map(([key,name])=>['projects/'+key+'/'+id,name]);
  const townLinks=[[index,'Browse '+rows.length+' individual project records'],...sections.slice(0,3)];
  for(const r of rows.filter(r=>rows.filter(y=>y.group===r.group).length===1))townLinks.push([projectDetails.get(r.id),r.name]);
  if(fs.existsSync(join('docs',id,'index.html')))appendNav(id,'Explore projects in '+label,townLinks);
  if(extraRoutes.has('businesses/locations/'+id))appendNav('businesses/locations/'+id,'Local project records',townLinks);
  const browse=[...sections];
  if(towns[id])browse.unshift([id,label+' town guide']);
  if(extraRoutes.has('businesses/locations/'+id))browse.push(['businesses/locations/'+id,'Business openings in '+label]);
  appendNav(index,'Explore '+label,browse);
  const grouped=new Map();
  for(const r of rows){if(!grouped.has(r.group))grouped.set(r.group,[]);grouped.get(r.group).push(r)}
  for(const group of grouped.values()){
   group.sort((a,b)=>a.name.localeCompare(b.name));
   group.forEach((r,i)=>{
    const related=[group[i-1],group[i+1]].filter(Boolean).map(x=>[projectDetails.get(x.id),x.name]);
    appendNav(projectDetails.get(r.id),'More in '+label,[[index,'All project records in '+label],...related]);
   });
  }
 }
 for(const [id,name] of Object.entries(towns)){
  if(!byLocation.has(id))appendNav(id,'Browse project categories in '+name,categories.filter(([k])=>extraRoutes.has('projects/'+k+'/'+id)).map(([k,n])=>['projects/'+k+'/'+id,n]));
 }
 for(const [slug,label,key] of categories){
  if(!extraRoutes.has('projects/'+slug))continue;
  const family=['homes','business','other'].includes(key);
  const related=categories.filter(([s,,k])=>s!==slug&&extraRoutes.has('projects/'+s)&&(family?k==='business'||key==='business':k==='business')).map(([s,n])=>['projects/'+s,n]);
  appendNav('projects/'+slug,'Explore other project categories',related);
 }
 for(const [slug,title] of groups){
  const route='businesses/'+slug;
  if(!extraRoutes.has(route))continue;
  appendNav(route,'Browse other business statuses',groups.filter(([s])=>s!==slug&&extraRoutes.has('businesses/'+s)).map(([s,n])=>['businesses/'+s,n]));
  const localLinks=Object.entries(towns).filter(([id])=>extraRoutes.has('businesses/locations/'+id+'/'+slug)).sort((a,b)=>a[1].localeCompare(b[1]));
  if(localLinks.length){
   const file=join('docs',route,'index.html'),html=readFileSync(file,'utf8');
   const block='<nav aria-label="Browse by town" data-nn-local-status><h2>Explore '+esc(title.toLowerCase())+' by town</h2><ul>'+localLinks.map(([id,name])=>'<li><a href="/businesses/locations/'+esc(id)+'/'+esc(slug)+'/">'+esc(name)+'</a></li>').join('')+'</ul></nav>';
   writeFileSync(file,html.replace('</main>',()=>block+'</main>'));
  }
 }
 // Provide two independent discovery paths to each new local status page.
 for(const [id,name] of Object.entries(towns)){
  const links=groups.filter(([slug])=>extraRoutes.has('businesses/locations/'+id+'/'+slug));
  if(!links.length)continue;
  const file=join('docs',id,'index.html');
  let html=readFileSync(file,'utf8').replace(/<nav data-nn-town-status="true"[\s\S]*?<\/nav>/g,'');
  const block='<nav data-nn-town-status="true" aria-label="Business statuses in '+esc(name)+'"><h2>Business updates in '+esc(name)+'</h2><ul>'+links.map(([slug,title])=>'<li><a href="/businesses/locations/'+esc(id)+'/'+esc(slug)+'/">'+esc(title)+'</a></li>').join('')+'</ul></nav>';
  const marker=html.includes('</main>')?'</main>':'<footer';
  if(!html.includes(marker))throw Error('Missing local business status navigation target '+id);
  writeFileSync(file,html.replace(marker,()=>block+marker));
 }
 for(const r of developments){
  const id=Object.keys(towns).find(k=>towns[k]===r.place);
  const more=developments.filter(x=>x.place===r.place&&x.route!==r.route).slice(0,3).map(x=>[x.route,x.label]);
  if(id)more.unshift([id,r.place+' town guide']);
  appendNav(r.route,'More in '+r.place,more);
 }
 const pi='docs/projects/index.html',piHtml=readFileSync(pi,'utf8');
 writeFileSync(pi,piHtml.replace('</main>','<h2>Individual development records by location</h2><ul>'+projectIndexes.sort((a,b)=>a[0].localeCompare(b[0])).map(([n,l,c])=>'<li><a href="/'+l+'/">'+esc(n)+'</a> — '+c+' records</li>').join('')+'</ul></main>'));

 console.log('SEO categories: '+projectHubs.length+' statewide categories; '+[...extraRoutes].filter(x=>x.startsWith('projects/')&&x.split('/').length===3).length+' local category hubs');
 const directoryFile='docs/businesses/index.html',directoryHtml=readFileSync(directoryFile,'utf8');
 const hubs=[...extraRoutes].filter(x=>x.startsWith('businesses/')||x==='developments'||x==='projects');
 writeFileSync(directoryFile,directoryHtml.replace('</main>','<h2>Explore by location or status</h2><ul>'+hubs.map(x=>'<li><a href="/'+x+'/">'+esc(x==='developments'?'Development updates':towns[x.split('/').at(-1)]||x.split('/').at(-1).replaceAll('-',' '))+'</a></li>').join('')+'</ul></main>'));
 const guides=localGuides({towns,records,renderCard,projectDetails,projectRows,developments,extraRoutes,esc,json,page,base});
 const shared=sharedProjects(JSON.parse(readFileSync('regional-reviews.json','utf8')),towns);
 if(shared.length){
 page('regional-projects','Shared regional development projects | NextNearby','Source-linked infrastructure and other developments serving multiple North Carolina communities. Separate from municipal totals.','<section class="hero"><h1>Shared regional projects</h1><p>'+shared.length+' distinct shared projects. Each is counted once here and excluded from municipal totals.</p></section>'+shared.map(r=>sharedCard(r,towns,esc)).join(''),[['Home',base+'/'],['Shared regional projects',base+'/regional-projects/']]);
 extraRoutes.add('regional-projects');
 for(const [slug,name] of Object.entries(towns)){
 const relevant=shared.filter(r=>r.communities.includes(slug));if(!relevant.length)continue;
 const file=join('docs',slug,'index.html');const html=readFileSync(file,'utf8');
 if(!html.includes('id="shared-regional-projects"'))writeFileSync(file,html.replace('</header>',()=>'</header><section class="nn-local" id="shared-regional-projects"><h2>Shared regional projects</h2><p>Separate from municipal project totals.</p><ul>'+relevant.map(r=>'<li><a href="/regional-projects/#'+esc(r.id)+'">'+esc(r.name)+'</a><small>'+esc(r.status)+'</small></li>').join('')+'</ul><p><a href="/regional-projects/">All shared regional projects</a></p></section>'));
 }
 const file='docs/local/index.html';writeFileSync(file,readFileSync(file,'utf8').replace('</main>','<p><a href="/regional-projects/">Shared regional projects</a></p></main>'));
 }

 const market=marketRows(towns,projectRows,records);
 page('market','North Carolina Commercial Development Market Explorer | NextNearby','Compare sourced commercial and housing development records by town and business category.',marketPage(market,esc),[['Home',base+'/'],['Market Explorer',base+'/market/']]);
 extraRoutes.add('market');
 {const file='docs/market/index.html',html=readFileSync(file,'utf8');writeFileSync(file,html.replace('</main>','<p><a href="/commercial-properties/">Find commercial development sites</a></p></main>'));}
 const localFile='docs/local/index.html';writeFileSync(localFile,readFileSync(localFile,'utf8').replace('</main>','<p><a href="/market/">Explore commercial development by industry</a></p></main>'));
 const home='docs/index.html';
 const h=readFileSync(home,'utf8').replace('<a href="counties/">Browse all 100','<a href="/local/">Compare projects by town &rsaquo;</a> &middot; <a href="counties/">Browse all 100');
 if(!h.includes('data-nn-seo-directory'))writeFileSync(home,h.replace('</footer>','<p data-nn-seo-directory><a href="/market/">Market Explorer</a> · <a href="/local/">North Carolina town guides</a> · <a href="/businesses/">Business opening and development records</a> · <a href="/projects/">Development project categories</a> · <a href="/developments/">Development updates</a> · <a href="/businesses/coming-soon/">Coming soon</a></p></footer>'));
 page('transportation','North Carolina Transportation Intelligence | NextNearby','Search official NCDOT transportation program listings by county, project ID, category and scheduled construction year.','<section class="hero"><h1>Transportation Intelligence</h1><p>Explore the 2026–2035 NCDOT transportation program. Scheduled years do not confirm active construction or completion. These listings are separate from municipal totals and may overlap regional research.</p></section><p><a href="/regional-projects/">Reviewed regional projects</a> · <a href="https://www.ncdot.gov/initiatives-policies/Transportation/stip/Pages/default.aspx" rel="noopener noreferrer">Official NCDOT program</a></p><section id="transport-directory"><label>Search project ID, road or description <input id="transport-query" type="search"></label><label>County <select id="transport-county"><option value="">All counties</option></select></label><label>Scheduled construction year <select id="transport-year"><option value="">All years</option></select></label><p id="transport-status" role="status">Loading validated program snapshot…</p><div id="transport-results" class="grid"></div><button type="button" id="transport-more" hidden>Show more</button><noscript>JavaScript is required to search the program snapshot.</noscript></section><script src="/transportation-directory.js" defer></script>',[['Home',base+'/'],['Transportation Intelligence',base+'/transportation/']]);
 extraRoutes.add('transportation');
 for(const file of ['docs/index.html','docs/counties/index.html']){const html=readFileSync(file,'utf8');if(!html.includes('href="/transportation/"'))writeFileSync(file,html.replace('</footer>','<p><a href="/transportation/">Transportation Intelligence</a></p></footer>'));}
 for(const county of JSON.parse(readFileSync('nc-municipalities.json','utf8')).counties){const file=join('docs','counties',county.toLowerCase().replaceAll(' ','-'),'index.html');if(fs.existsSync(file)){const html=readFileSync(file,'utf8');if(!html.includes('href="/transportation/?county='))writeFileSync(file,html.replace('</main>','<p><a href="/transportation/?county='+encodeURIComponent(county)+'">Explore '+esc(county)+' County transportation projects</a></p></main>'));}}
 const transportRoutes=[];
 if(fs.existsSync('docs/transportation-data.json')){
  const pages=transportationPages(JSON.parse(readFileSync('docs/transportation-data.json','utf8')),JSON.parse(readFileSync('nc-municipalities.json','utf8')).counties,esc);
  for(const p of pages){
   page(p.route,p.title,p.description,p.body,[['Home',base+'/'],['Transportation Intelligence',base+'/transportation/'],[p.county+' County',base+'/'+p.route+'/']]);
   extraRoutes.add(p.route);transportRoutes.push(p.route);
   const file=join('docs','counties',p.route.split('/')[1],'index.html');
   const html=readFileSync(file,'utf8');
   if(!html.includes('href="/'+p.route+'/"'))writeFileSync(file,html.replace('</main>','<p><a href="/'+p.route+'/">Browse '+p.count+' transportation program listings</a></p></main>'));
  }
  const file='docs/transportation/index.html';
  writeFileSync(file,readFileSync(file,'utf8').replace('</main>','<section><h2>Browse transportation projects by county</h2><ul>'+pages.map(p=>'<li><a href="/'+p.route+'/">'+esc(p.county)+' County ('+p.count+')</a></li>').join('')+'</ul></section></main>'));
 }
 // Final homepage navigation consolidation runs after all destination pages exist.
 {const file='docs/index.html';let html=readFileSync(file,'utf8');
 const marker='<section class="business-preview">';
 if(!html.includes(marker))throw Error('Homepage directory anchor missing');
 const menu="<section id=\"explore-directory\" aria-labelledby=\"explore-directory-heading\"><div class=\"section-head\"><h2 id=\"explore-directory-heading\">Explore NextNearby</h2><a href=\"#areas\">Find a town &rsaquo;</a></div><div class=\"nn-directory\"><section class=\"nn-directory-group\"><h3>Business discovery</h3><div class=\"nn-directory-links\"><a href=\"/business-discovery/\"><strong>New businesses</strong><small>Find verified businesses and announcements</small><span aria-hidden=\"true\">›</span></a><a href=\"/centers/\"><strong>Shopping centers</strong><small>Browse tenants by location</small><span aria-hidden=\"true\">›</span></a><a href=\"/opening-calendar/\"><strong>Opening calendar</strong><small>Source-supported opening dates</small><span aria-hidden=\"true\">›</span></a><a href=\"/replacements/\"><strong>Business replacements</strong><small>Track tenant changes</small><span aria-hidden=\"true\">›</span></a><a href=\"/commercial-properties/\"><strong>Commercial properties</strong><small>Explore development sites</small><span aria-hidden=\"true\">›</span></a></div></section><section class=\"nn-directory-group\"><h3>Explore development</h3><div class=\"nn-directory-links\"><a href=\"/search/?category=homes\"><strong>Housing</strong><small>Subdivisions and residential projects</small><span aria-hidden=\"true\">›</span></a><a href=\"/map/\"><strong>Development map</strong><small>Explore mapped projects</small><span aria-hidden=\"true\">›</span></a><a href=\"/progress/\"><strong>Progress tracker</strong><small>Recorded project milestones</small><span aria-hidden=\"true\">›</span></a><a href=\"/transportation/\"><strong>Transportation</strong><small>Road and infrastructure projects</small><span aria-hidden=\"true\">›</span></a></div></section><section class=\"nn-directory-group\"><h3>Your community</h3><div class=\"nn-directory-links\"><a href=\"/local-events/\"><strong>Local events &amp; deals</strong><small>Community calendars and reviewed offers</small><span aria-hidden=\"true\">›</span></a><a href=\"/radar/\"><strong>Development radar</strong><small>New proposals, hearings and permits</small><span aria-hidden=\"true\">›</span></a><a href=\"/community-digest/\"><strong>Community digest</strong><small>Recent recorded changes</small><span aria-hidden=\"true\">›</span></a><a href=\"/saved/\"><strong>Saved &amp; followed towns</strong><small>Watchlists and updates</small><span aria-hidden=\"true\">›</span></a><a href=\"/report-update/\"><strong>Report an update</strong><small>Share a public source for review</small><span aria-hidden=\"true\">›</span></a></div></section></div></section>";
 if(!html.includes('id="explore-directory"'))html=html.replace(marker,()=>menu+marker);
 // Restore compact category navigation.
 const categoryLinks=[['restaurants','Restaurants'],['coffee','Coffee & bakeries'],['grocery','Grocery'],['retail','Shopping & retail'],['health','Healthcare'],['fitness','Fitness'],['hotels','Hotels'],['entertainment','Entertainment'],['auto','Automotive'],['services','Local services'],['industrial','Industrial & office'],['housing','Housing']];
 const categoryIcons={restaurants:'M4 3v7m3-7v7m3-7v7M4 7v3a3 3 0 0 0 6 0M7 13v8M18 3c-3 3-4 7-4 10h4m0-10v18',coffee:'M3 8h14v6a5 5 0 0 1-5 5H8a5 5 0 0 1-5-5V8m14 1h2a3 3 0 0 1 0 6h-2M7 2v3m4-3v3m4-3v3',grocery:'M2 3h3l3 12h11l3-9H6m3 14h.01m9 0h.01',retail:'M4 8h16l1 13H3L4 8m4 0V6a4 4 0 0 1 8 0v2',health:'M9 3h6v6h6v6h-6v6H9v-6H3V9h6z',fitness:'M3 9v6m3-8v10m12-10v10m3-8v6M6 12h12',hotels:'M3 18V5m0 10h18v5m0-5V9H10v6M3 9h5v6',entertainment:'M3 7h18v4a2 2 0 0 0 0 4v4H3v-4a2 2 0 0 0 0-4zM15 7v12',auto:'M3 16V11l3-6h12l3 6v5M3 16h18M6 16v3m12-3v3M6 11h12',services:'M3 7h18v14H3zM8 7V3h8v4M3 12h18',industrial:'M3 21V9l6 4V9l6 4V3h4v18z',housing:'M3 11l9-8 9 8v10H3zM9 21v-7h6v7'};
 const categoryNav='<section id="browse-categories" aria-labelledby="browse-categories-heading"><div class="section-head"><h2 id="browse-categories-heading">Browse by category</h2><a href="/projects/">View all &rsaquo;</a></div><div class="nn-category-rail" tabindex="0" role="group" aria-label="Scrollable project categories">'+categoryLinks.filter(([slug])=>extraRoutes.has('projects/'+slug)).map(([slug,label])=>'<a href="/projects/'+slug+'/"><svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="'+categoryIcons[slug]+'"/></svg><span>'+esc(label)+'</span></a>').join('')+'</div><p class="muted nn-category-hint">Swipe left or right to explore more categories.</p></section>';
 if(!html.includes('id="browse-categories"'))html=html.replace('<section id="explore-directory"',()=>categoryNav+'<section id="explore-directory"');
 // Remove only redundant one-link paragraphs generated by value-expansion modules.
 const grouped=new Set(["/business-discovery/","/opening-calendar/","/replacements/","/commercial-properties/","/search/","/map/","/progress/","/transportation/","/local-events/","/community-digest/","/saved/","/report-update/"]);
 html=html.replace(/<p>\s*<a href="([^"]+)">[^<]*<\/a>\s*<\/p>/g,(match,href)=>grouped.has(href)?'':match);
 for(const route of grouped)if(!fs.existsSync(join('docs',route,'index.html')))throw Error('Homepage destination missing: '+route);
 writeFileSync(file,html);}
 for(const [file,marker] of [['docs/index.html','</form>'],['docs/map/index.html','</h1>']]){
  const source=readFileSync(file,'utf8');
  if(!source.includes(marker))throw Error('Missing nearby link target '+file);
  if(!source.includes('href="/nearby/"'))writeFileSync(file,source.replace(marker,marker+'<p><a href="/nearby/" style="display:inline-block;padding:9px 0;font-weight:700">◎ Coming Around Me →</a></p>'));
 }
 const urls=new Set([...readFileSync('docs/sitemap.xml','utf8').matchAll(/<loc>(.*?)<\/loc>/g)].map(m=>m[1]).filter(u=>u.startsWith(base+'/')));
 urls.add(publicUrl('businesses/'));
 for(const route of extraRoutes)urls.add(publicUrl(route+'/'));
 for(const r of records)urls.add(publicUrl('businesses/'+r.id+'/'));
 const countyPaths=[...urls].map(u=>new URL(u).pathname.slice(1,-1)).filter(x=>/^counties\/[a-z-]+$/.test(x)).sort();
 countyPaths.forEach((p,i)=>{
  const siblings=[countyPaths[i-1],countyPaths[i+1]].filter(Boolean).map(x=>[x,plain(readFileSync(join('docs',x,'index.html'),'utf8').match(/<title>(.*?)<\/title>/i)?.[1]||x).replace(/^NextNearby\s*\|\s*/,'')]);
  appendNav(p,'Counties A–Z',[...siblings,['counties','All North Carolina counties']]);
 });
 const regions=[...urls].map(u=>new URL(u).pathname.slice(1,-1)).filter(x=>/^regions\/[a-z-]+$/.test(x));
 appendNav('counties','Browse regional guides',regions.map(x=>[x,x.slice(8).replace(/^nc-/,'').replaceAll('-',' ').replace(/\b\w/g,c=>c.toUpperCase())+' region']));
 const inventory={center:[...extraRoutes].filter(x=>x.startsWith("centers/")),hubs:["centers","radar","business-discovery","opening-calendar"],town:Object.keys(towns),business:records.map(x=>'businesses/'+x.id),development:developments.map(x=>x.route),project:[...detailRoutes],county:countyPaths,...(transportRoutes.length?{transportation:transportRoutes}:{})};
 writeFileSync('docs/discovery-sample.json',JSON.stringify(Object.fromEntries(Object.entries(inventory).map(([k,v])=>[k,v.filter(x=>urls.has(base+'/'+x+'/')).sort()]))));
 urls.add(base+'/nearby/');
 let metadata=0;
 for(const url of urls){
  const route=new URL(url).pathname;
  const file=join('docs',route,'index.html');
  if(!fs.existsSync(file))continue;
  let html=readFileSync(file,'utf8');
  if(!/<\/head>/i.test(html))continue;
  if(isNoindex(html)){urls.delete(url);continue;}
  let title=plain(html.match(/<title>([\s\S]*?)<\/title>/i)?.[1]||'NextNearby');
  const name=title.replace(/^NextNearby\s*\|\s*/,'');
  const town=towns[route.replace(/^\/|\/$/g,'')];
  // Rewrite only town pages with the standard legacy title; preserve custom guides.
  if(town&&!/ county$/i.test(town)&&/^NextNearby\s*\|\s*What's Coming to /i.test(title)){
   title='New Businesses & Developments in '+town+', NC | NextNearby';
   const description='Explore reported new businesses, housing developments, rezonings and project updates in '+town+', North Carolina. Review statuses and sources.';
   html=html.replace(/<title>[\s\S]*?<\/title>/i,()=>'<title>'+esc(title)+'</title>');
   html=html.replace(/<meta\b[^>]*name=["']description["'][^>]*>/i,()=>'<meta name="description" content="'+esc(description)+'">');
   html=html.replace(/<meta\b[^>]*property=["']og:title["'][^>]*>/i,()=>'<meta property="og:title" content="'+esc(title)+'">');
   html=html.replace(/<meta\b[^>]*property=["']og:description["'][^>]*>/i,()=>'<meta property="og:description" content="'+esc(description)+'">');
   writeFileSync(file,html);
  }
  const desc=town?'Explore new businesses, housing, planning and development records in '+town+', North Carolina. Check project statuses and cited sources.':'Explore '+name+' on NextNearby, with local discovery resources and available North Carolina development records.';
  let tags='';
  if(!canonicals(html).length)tags+='<link rel="canonical" href="'+esc(url)+'">';
  if(!metaTags(html,'name','description').length)tags+='<meta name="description" content="'+esc(desc)+'">';
  if(!metaTags(html,'property','og:title').length)tags+='<meta property="og:title" content="'+esc(title)+'">';
  if(!metaTags(html,'property','og:url').length)tags+='<meta property="og:url" content="'+esc(url)+'">';
  if(!html.includes('application/ld+json')){
   const graph={'@context':'https://schema.org','@type':town||route.startsWith('/counties/')?'CollectionPage':'WebPage',url,name:title,inLanguage:'en-US',isPartOf:{'@type':'WebSite',name:'NextNearby',url:base+'/'}};
   tags+='<script type="application/ld+json">'+json(graph)+'</script>';
  }
  if(!metaTags(html,'property','og:description').length)tags+='<meta property="og:description" content="'+esc(desc)+'">';
  if(tags){writeFileSync(file,html.replace(/<\/head>/i,()=>tags+'</head>'));metadata++}
 }
 for(const route of extraRoutes){const file=join('docs',route,'index.html'),html=readFileSync(file,'utf8');if(!html.includes('rel="canonical" href="'+publicUrl(route+'/')+'"'))throw Error('SEO canonical mismatch '+route)}
 for(const r of records){const route='businesses/'+r.id+'/';const html=readFileSync(join('docs',route,'index.html'),'utf8');if(!html.includes('rel="canonical" href="'+publicUrl(route)+'"'))throw Error('SEO detail canonical mismatch '+route)}

 // Install shared navigation and footer before measuring the final crawl graph.
 await import('./install-design.mjs');
 // Run after municipal regeneration and appearance installation on every publish.
 for(const route of new Set(['','nearby','saved','business-verification','businesses','opening-calendar','business-discovery',
   ...Object.keys(towns),'harnett-county',...records.map(r=>'businesses/'+r.id),...extraRoutes].filter(x=>!x.includes('/')||x.startsWith('centers/')||x.startsWith('businesses/')))){
  const path=join('docs',route,'index.html');
  if(!fs.existsSync(path))continue;
  let h=readFileSync(path,'utf8');
  h=h.replace(/<div class="listing-grid">([\s\S]*?)<\/div>/g,(_,body)=>
   '<div class="nn-cards">'+body.replace(/<a href="[^"]*business-verification\/#([a-z0-9-]+)">[\s\S]*?<\/a>/g,(original,id)=>
    views.has(id)?cards.card(views.get(id)):original)+'</div>');
  if(/<li><a href="\/businesses\/[a-z0-9-]+\/">/.test(h)&&towns[route])throw Error('Unconverted town business list: '+route);
  if(route==='nearby')continue; // Static page loads the same renderer directly.
  if(!h.includes('nn-cards')&&!h.includes('data-watch-business'))continue;
  h=h.replaceAll('<script src="/business-watchlist.js" defer></script>','');
  const assets='<link rel="stylesheet" href="/business-cards.css">'+
   (route==='saved'?'<script src="/business-cards.js"></script>':'')+
   '<script src="/business-watchlist.js" defer></script>';
  writeFileSync(path,h.replace('</head>',assets+'</head>'));
 }
 // NN-SEO-11: source-based homepage summary and direct contextual links.
 // Run after appearance installation so these visible links remain in final HTML.
 function discoverySection(route,id,title,body){
  const target=join('docs',route,'index.html');
  if(!fs.existsSync(target))return;
  const html=readFileSync(target,'utf8');
  if(html.includes('id="'+id+'"'))return;
  const marker=html.includes('</main>')?'</main>':'<footer';
  if(!html.includes(marker))throw Error('Missing discovery section anchor: '+route);
  writeFileSync(target,html.replace(marker,()=>'<section class="nn-local" id="'+id+'" aria-labelledby="'+id+'-heading"><h2 id="'+id+'-heading">'+esc(title)+'</h2>'+body+'</section>'+marker));
 }
 const linkList=items=>'<ul>'+items.filter(([route])=>urls.has(publicUrl(route+'/'))&&fs.existsSync(join('docs',route,'index.html'))).map(([route,label])=>'<li><a href="/'+esc(route)+'/">'+esc(label)+'</a></li>').join('')+'</ul>';
 const priority=['fuquay-varina','clayton','angier','apex','holly-springs','dunn','lillington','sanford','zebulon'];
 const priorityLinks=priority.filter(id=>towns[id]).map(id=>[id,towns[id]]);
 const discoveryLinkCards=(items,label)=>'<ul class="nn-discovery-grid" aria-label="'+esc(label)+'">'+items.filter(([route])=>urls.has(publicUrl(route+'/'))&&fs.existsSync(join('docs',route,'index.html'))).map(([route,name])=>'<li><a href="/'+esc(route)+'/"><svg viewBox="0 0 24 24" aria-hidden="true" class="nn-discovery-icon"><path d="M20 10c0 5-8 11-8 11S4 15 4 10a8 8 0 1 1 16 0z"/><circle cx="12" cy="10" r="2.5"/></svg><span class="nn-discovery-name">'+esc(name)+(towns[route]?'<small>Explore town</small>':'')+'</span><span aria-hidden="true" class="nn-discovery-arrow">›</span></a></li>').join('')+'</ul>';
 discoverySection('','nn-local-research','North Carolina coverage',
  '<p class="nn-discovery-intro">Explore the scope of published business and development records.</p><div class="nn-discovery-stats"><div><strong>'+records.length.toLocaleString('en-US')+'</strong><span>Published business records</span></div><div><strong>'+detailRoutes.size.toLocaleString('en-US')+'</strong><span>Source-linked municipal project records</span></div></div><details class="nn-discovery-more"><summary>Browse popular towns and research tools</summary><h3>Popular towns</h3>'+discoveryLinkCards(priorityLinks,'Popular towns')+'<a class="nn-discovery-all" href="/local/">Explore all communities <span aria-hidden="true">›</span></a>'+discoveryLinkCards([['businesses','Business directory'],['projects','Project categories'],['centers','Shopping centers & tenants'],['transportation','County transportation'],['editorial-standards','Editorial standards']],'Research tools')+'</details><p class="nn-discovery-note">Counts represent published records, not confirmed openings or distinct developments. Review original sources and reported stages; coverage varies by community.</p>');
 const townLookup=new Map(Object.entries(towns).map(([id,name])=>[name,id]));
 const recordGroups=new Map(),developmentGroups=new Map();
 for(const r of records){const id=townLookup.get(r.place);if(!id)continue;if(!recordGroups.has(id))recordGroups.set(id,[]);recordGroups.get(id).push(r)}
 for(const r of developments){const id=townLookup.get(r.place);if(!id)continue;if(!developmentGroups.has(id))developmentGroups.set(id,[]);developmentGroups.get(id).push(r)}
 for(const [id,name] of Object.entries(towns)){
  const businesses=recordGroups.get(id)||[],develop=developmentGroups.get(id)||[],projects=byLocation.get(id)||[];
  if(!businesses.length&&!develop.length&&!projects.length)continue;
  const items=[['businesses/locations/'+id,'All business records in '+name],['project-index/'+id,'All individual project records in '+name],...businesses.slice(0,8).map(r=>['businesses/'+r.id,r.label+' — '+r.state]),...develop.slice(0,5).map(r=>[r.route,r.label])];
  discoverySection(id,'nn-town-research','Business openings and development research in '+name,
   '<div class="nn-discovery-stats"><div><strong>'+businesses.length+'</strong><span>Business records</span></div><div><strong>'+projects.length+'</strong><span>Municipal project records</span></div></div>'+discoveryLinkCards(items.slice(0,2),'Local directories')+'<details class="nn-discovery-more"><summary>Related business and development records</summary>'+discoveryLinkCards(items.slice(2),'Related records')+'</details><p class="nn-discovery-note">Published records can overlap. Review reported stages and original sources.</p>');
 }
 // Link business records to their local directory and related records, without inventing details.
 for(const r of records){
  const id=townLookup.get(r.place);if(!id)continue;
  const related=(recordGroups.get(id)||[]).filter(x=>x.id!==r.id).slice(0,4);
  discoverySection('businesses/'+r.id,'nn-related-local','More business and development records in '+r.place,
   linkList([[id,r.place+' town guide'],['businesses/locations/'+id,'Business records in '+r.place],['project-index/'+id,'Municipal project records in '+r.place],...related.map(x=>['businesses/'+x.id,x.label+' — '+x.state])]));
 }
 // Source-backed discovery improvements: use actual published records, never inferred openings.
 const localPriority=[...new Set([...priority,'cary','chapel-hill'])].filter(id=>towns[id]&&urls.has(publicUrl(id+'/')));
 const localHighlights=localPriority.map(id=>{
  const business=recordGroups.get(id)||[],projects=byLocation.get(id)||[];
  const featured=business.find(r=>['coming_soon','announced','approved','under_review','proposed'].includes(r.status))||business[0];
  const project=projects.find(r=>r.group==='homes')||projects[0];
  const pin='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 10c0 5-8 11-8 11S4 15 4 10a8 8 0 1 1 16 0z"/><circle cx="12" cy="10" r="2.5"/></svg>';
  const featuredRow=(kind,route,name,status)=>'<div class="nn-town-feature"><span class="nn-town-kind">'+kind+'</span><a href="/'+esc(route)+'/">'+esc(name)+'</a><span class="nn-town-status">'+esc(status)+'</span></div>';
  const directory='businesses/locations/'+id;
  const businessHref=extraRoutes.has(directory)?'/'+directory+'/':'/'+id+'/#businesses';
  return '<article class="nn-town-card" data-town-slug="'+esc(id)+'"><h3>'+pin+'<a href="/'+esc(id)+'/">'+esc(towns[id])+'</a></h3><div class="nn-town-stats"><a href="'+esc(businessHref)+'"><strong>'+business.length+'</strong><span>Business records</span></a><a href="/project-index/'+esc(id)+'/"><strong>'+projects.length+'</strong><span>Project records</span></a></div>'+
   (featured?featuredRow('Business','businesses/'+featured.id,featured.label,featured.state):'')+
   (project&&projectDetails.get(project.id)?featuredRow('Development',projectDetails.get(project.id),project.name,project.stage):'')+
   '<a class="nn-town-cta" href="/'+esc(id)+'/">Explore '+esc(towns[id])+' <span aria-hidden="true">→</span></a></article>';
 }).join('');
 discoverySection('','nn-local-highlights','Explore Your Town',
  '<p class="nn-town-intro">Discover reported business openings, housing proposals and local developments.</p><div class="nn-town-tools" hidden><label for="nn-town-query">Find a featured town</label><input type="search" id="nn-town-query" placeholder="Search towns…" autocomplete="off"><p id="nn-town-results" role="status" aria-live="polite"></p></div><div class="nn-town-grid">'+localHighlights+'</div><a class="nn-town-all" href="/local/">Browse all towns <span aria-hidden="true">→</span></a><details class="nn-discovery-more"><summary>More ways to explore</summary><p><a href="/business-discovery/">Business announcements and openings</a> · <a href="/projects/">Development categories</a></p><p>Counts represent published records, not confirmed openings or distinct developments. Coverage varies by community. Review original sources and reported statuses before making plans.</p></details>');
 // NN-UI-07: move town highlights ahead of the secondary statewide research summary.
 {
  const home='docs/index.html',h=readFileSync(home,'utf8');
  const town=h.match(/<section class="nn-local" id="nn-local-highlights"[\s\S]*?<\/section>/);
  const coverage=h.indexOf('<section class="nn-local" id="nn-local-research"');
  if(town&&coverage>=0&&town.index>coverage){
   const without=h.slice(0,town.index)+h.slice(town.index+town[0].length);
   writeFileSync(home,without.slice(0,coverage)+town[0]+without.slice(coverage));
  }
 }
 // Give crawlers and readers direct contextual links from development updates to their community.
 for(const r of developments){
  const id=townLookup.get(r.place);if(!id)continue;
  const related=(developmentGroups.get(id)||[]).filter(x=>x.route!==r.route).slice(0,3);
  discoverySection(r.route,'nn-development-context','Explore development records in '+r.place,
   linkList([[id,r.place+' town guide'],['project-index/'+id,'Individual municipal projects in '+r.place],['businesses/locations/'+id,'Business records in '+r.place],...related.map(x=>[x.route,x.label])]));
 }
 // Use source-backed status and location in visible, descriptive link text on the business hub.
 const directoryHighlights=localPriority.flatMap(id=>(recordGroups.get(id)||[]).filter(r=>['coming_soon','announced','approved','under_review','proposed'].includes(r.status)).slice(0,2));
 if(directoryHighlights.length)discoverySection('businesses','nn-business-discovery-context','Reported upcoming businesses by community',
  '<p>Selected future business records from the published directory. Reported project progress are not confirmed opening dates.</p>'+linkList(directoryHighlights.map(r=>['businesses/'+r.id,r.label+' in '+r.place+' — '+r.state]))+'<p><a href="/opening-calendar/">Review source-supported opening dates</a></p>');
 // Connect each town's published directories to its source-backed records and adjacent hub.
 for(const [id,name] of Object.entries(towns)){
  const businessRoute='businesses/locations/'+id,projectRoute='project-index/'+id;
  const related=[[id,name+' town guide'],['local','All communities'],['businesses','Business directory'],['projects','Development categories']];
  discoverySection(businessRoute,'nn-directory-context','More local research in '+name,
   linkList([...related,[projectRoute,'Municipal project records in '+name]]));
  discoverySection(projectRoute,'nn-project-directory-context','Explore more in '+name,
   linkList([...related,[businessRoute,'Business records in '+name]]));
 }
 publishSpanish({base,urls,esc,records,projects:projectRows});
 publishTownPairs({base,urls,esc,towns,townIdentity});
 connectWilson();
 connectWayne();
 console.log('Bilingual county roster',checkCountyPages());
 writeFileSync('docs/sitemap.xml','<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+[...urls].sort().map(u=>'<url><loc>'+esc(u)+'</loc></url>').join('\n')+'\n</urlset>\n');
 // Public SEO audit contains only route-level technical information, never visitor data.
 const audit={guides,built:new Date().toISOString(),host:base,total:urls.size,generated:0,issues:[],warnings:[],duplicateTitles:[]};
 const supplemental=[];
 for(const path of readdirSync('docs',{recursive:true})){
  if(!/^(regions|county-leads|source-health|research-leads|announcement-leads|saved)\/.*index\.html$/.test(path))continue;
  const href=base+'/'+path.slice(0,-10);
  if(urls.has(href))continue;
  const file=join('docs',path),html=readFileSync(file,'utf8');
  if(isNoindex(html))continue;
  const updated=supplementalHead(html,href);
  if(updated!==html)writeFileSync(file,updated);
  if(!canonicals(html).length)validatePreferred(updated,href);
  supplemental.push(new URL(href).pathname);
 }
 audit.supplementalRoutes=supplemental.sort();
 const titleRoutes=new Map();
 const inbound=new Set(),edges=new Map(),parents=new Map();
 const known=new Set([...urls].map(x=>new URL(x).pathname));
 audit.canonicalCount=0;audit.structuredPages=0;
 // Bilingual SEO checks cover published translations, not a claim of full translation.
 const bilingual={english:0,spanish:0,paired:0,issueCount:0,issues:[],untranslatedEnglish:0};
 const languageIssue=(route,issue)=>{bilingual.issueCount++;if(bilingual.issues.length<100)bilingual.issues.push({route,issue});};
 const languageRoutes=new Set([...urls].map(h=>new URL(h).pathname));
 for(const route of languageRoutes){
  if(route==='/es/'||route.startsWith('/es/'))bilingual.spanish++;
  else{bilingual.english++;if(!languageRoutes.has('/es'+route))bilingual.untranslatedEnglish++;}
 }
 audit.bilingual=bilingual;
 bilingual.metadata=[];
 const descriptionIssue=(route,issue)=>{
  languageIssue(route,issue);
  if(bilingual.metadata.length<100)bilingual.metadata.push({route,issue});
 };
 const descriptionRoutes=new Map();
 const contentRows=[];
 const contentOpportunities={shortTitles:[],longTitles:[],shortDescriptions:[],longDescriptions:[],duplicateDescriptions:[],deepPages:[]};

 const root=path.resolve('docs');
 function fileFor(url){
  const target=path.resolve(root,'.'+decodeURIComponent(url.pathname));
  if(target!==root&&!target.startsWith(root+path.sep))return null;
  if(!fs.existsSync(target))return null;
  return fs.statSync(target).isDirectory()?join(target,'index.html'):target;
 }
 for(const href of urls){
  const u=new URL(href),file=fileFor(u);
  if(!file||!fs.existsSync(file)){audit.issues.push({route:u.pathname,issue:'Missing sitemap target'});continue}
  const html=readFileSync(file,'utf8');
  if(u.origin!==base||u.search||u.hash||!u.pathname.endsWith('/'))audit.issues.push({route:u.pathname,issue:'Unexpected sitemap URL'});
  if(isNoindex(html))audit.issues.push({route:u.pathname,issue:'Noindex in sitemap'});
  const spanish=u.pathname==='/es/'||u.pathname.startsWith('/es/');
  const enRoute=spanish?u.pathname.slice(3):u.pathname;
  const esRoute='/es'+enRoute;
  const hasPair=languageRoutes.has(enRoute)&&languageRoutes.has(esRoute);
  const alternates=headTags(html,'link').filter(x=>x.rel?.toLowerCase().split(/\s+/).includes('alternate')&&x.hreflang);
  if(spanish&&!languageRoutes.has(enRoute))languageIssue(u.pathname,'Spanish page has no English sitemap counterpart');
  if(hasPair){
   if(spanish)bilingual.paired++;
   const lang=html.match(/<html\b[^>]*\blang\s*=\s*["']([^"']+)["']/i)?.[1]?.toLowerCase();
   if(!lang||!(lang===(spanish?'es':'en')||lang.startsWith((spanish?'es':'en')+'-')))languageIssue(u.pathname,'Incorrect document language');
   for(const [code,route] of [['en',enRoute],['es',esRoute],['x-default',enRoute]]){
    const tags=alternates.filter(x=>x.hreflang.toLowerCase()===code);
    if(tags.length!==1||tags[0].href!==base+route)languageIssue(u.pathname,'Missing, duplicate or incorrect '+code+' language alternate');
   }
   if(spanish){
    const text=h=>(metaTags(h,'name','description')[0]?.content||'').trim();
    const english=fileFor(new URL(base+enRoute)),es=text(html);
    if(!es)descriptionIssue(u.pathname,'Spanish description missing');
    else if(english&&fs.existsSync(english)&&es===text(readFileSync(english,'utf8')))descriptionIssue(u.pathname,'Spanish description is the same as English');
   }
   const langCanon=canonicals(html);
   if(langCanon.length!==1||langCanon[0].href!==href)languageIssue(u.pathname,'Language canonical mismatch');
  }
  for(const tag of alternates){
   try{const dest=new URL(tag.href);if(dest.origin!==base||dest.search||dest.hash||!languageRoutes.has(dest.pathname))languageIssue(u.pathname,'Language alternate absent from sitemap');}
   catch{languageIssue(u.pathname,'Invalid language alternate URL');}
  }
  for(const [,link] of html.matchAll(/<a\b[^>]*href=["']([^"']+)["']/gi)){
   try{
    const dest=new URL(link,href),p=dest.pathname.replace(/index\.html$/,'');
    if(dest.origin!==base||p===u.pathname||!known.has(p))continue;
    inbound.add(p);
    if(!edges.has(u.pathname))edges.set(u.pathname,new Set());
    edges.get(u.pathname).add(p);
    if(!parents.has(p))parents.set(p,new Set());
    parents.get(p).add(u.pathname);
   }catch{}
  }
  if(html.includes('application/ld+json'))audit.structuredPages++;
  const generated=html.includes('data-nn-seo-generated');
  if(generated){audit.generated++;contentRows.push({route:u.pathname,html});}
  validatePreferred(html,href);
  audit.canonicalCount++;
  const title=plain(html.match(/<title>([\s\S]*?)<\/title>/i)?.[1]||'');
  if(!title)audit.issues.push({route:u.pathname,issue:'Missing title'});
  else{if(!titleRoutes.has(title))titleRoutes.set(title,[]);titleRoutes.get(title).push(u.pathname)}
  if(!metaTags(html,'name','description').length)audit.issues.push({route:u.pathname,issue:'Missing description'});
  // Advisory heuristics only: Google has no fixed title or description length limit.
  if(title&&title.length<25)contentOpportunities.shortTitles.push({route:u.pathname,length:title.length});
  if(title.length>65)contentOpportunities.longTitles.push({route:u.pathname,length:title.length});
  const meta=metaTags(html,'name','description')[0];
  const description=plain(meta?.content||'');
  if(meta&&description.length<70)contentOpportunities.shortDescriptions.push({route:u.pathname,length:description.length});
  if(description.length>170)contentOpportunities.longDescriptions.push({route:u.pathname,length:description.length});
  if(description){const key=description.toLowerCase();if(!descriptionRoutes.has(key))descriptionRoutes.set(key,[]);descriptionRoutes.get(key).push(u.pathname);}

  if(generated){
   for(const [,link] of html.matchAll(/<a\b[^>]*href=["']([^"']+)["']/gi)){
    try{const dest=new URL(link.replaceAll('&amp;','&'),href);if(dest.origin!==base)continue;const target=fileFor(dest);if(!target||!fs.existsSync(target))audit.issues.push({route:u.pathname,issue:'Missing internal link',target:dest.pathname})}
    catch{audit.issues.push({route:u.pathname,issue:'Malformed link'})}
   }
   for(const [,raw] of html.matchAll(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/gi)){try{JSON.parse(raw)}catch{audit.issues.push({route:u.pathname,issue:'Invalid structured JSON'})}}
  }
 }
 const distance=new Map([['/',0]]);
 for(const [source,n] of distance)for(const dest of edges.get(source)||[])if(!distance.has(dest))distance.set(dest,n+1);
 const depth={};
 for(const n of distance.values())depth[n]=(depth[n]||0)+1;
 audit.discovery={depth,maxDepth:Math.max(...distance.values()),unreachable:[...known].filter(p=>!distance.has(p)),singleSource:[...known].filter(p=>p!=='/'&&parents.get(p)?.size===1)};
 const weakCenters=centerGroups.filter(c=>(parents.get('/'+c.route+'/')?.size||0)<2);
 if(weakCenters.length)throw Error('Center internal-link regression: '+weakCenters.map(c=>c.route).join(', '));
 audit.unlinked=[...urls].map(x=>new URL(x).pathname).filter(p=>p!=='/'&&!inbound.has(p));
 for(const [description,routes] of descriptionRoutes)if(routes.length>1)contentOpportunities.duplicateDescriptions.push({routes});
 for(const [route,clicks] of distance)if(clicks>3)contentOpportunities.deepPages.push({route,clicks});
 contentOpportunities.deepPages.sort((a,b)=>b.clicks-a.clicks);
 Object.assign(contentOpportunities,contentReview(contentRows));
 audit.contentOpportunities=Object.fromEntries(Object.entries(contentOpportunities).map(([key,rows])=>[key,{count:rows.length,examples:rows.slice(0,50)}]));
 audit.contentOpportunityScope='Advisory metadata, generated main-content and internal-link heuristics; not Google ranking, indexing, or keyword demand measurements.';

 for(const [title,routes] of titleRoutes)if(routes.length>1)audit.duplicateTitles.push({title,routes});
 // Track municipal coverage against the full supported location registry, including zero-record locations.
 const coverageByTown=new Map(Object.entries(towns).map(([slug,name])=>[slug,{slug,name,total:0,homes:0,business:0,other:0,unclassified:0}]));
 for(const row of projectRows){
  const t=coverageByTown.get(row.slug);if(!t)continue;
  t.total++;if(['homes','business','other'].includes(row.group))t[row.group]++;else t.unclassified++;
 }
 const coverageRows=[...coverageByTown.values()].sort((a,b)=>a.total-b.total||a.name.localeCompare(b.name));
 audit.municipalCoverage={scope:'Published project-index records only; counts are not evidence of actual development activity or missing records.',indexTotal:projectRows.length,locations:coverageRows.length,zero:coverageRows.filter(t=>!t.total).length,low:coverageRows.filter(t=>t.total>0&&t.total<=5).length,noHousing:coverageRows.filter(t=>!t.homes).length,noCommercial:coverageRows.filter(t=>!t.business).length,rows:coverageRows};
 writeFileSync('docs/seo-health.json',JSON.stringify(audit));
 console.log('SEO audit: '+audit.total+' sitemap targets; '+audit.generated+' generated pages; '+audit.issues.length+' issues; '+audit.duplicateTitles.length+' duplicate title groups');
 // Generated page regressions should fail deployment; pre-existing issues are reported for review.
 const generatedIssues=audit.issues.filter(x=>/^\/(?:businesses|developments|projects|project|project-index)\//.test(x.route));
 if(bilingual.issueCount)throw Error('Invalid language links '+JSON.stringify(bilingual.issues.slice(0,5)));
 if(generatedIssues.length)throw Error('Generated SEO validation failed: '+JSON.stringify(generatedIssues.slice(0,8)));
 console.log('SEO expansion: '+developments.length+' development records, '+(extraRoutes.size-developments.length)+' hubs; generated route canonical checks passed');
 console.log('SEO build: '+records.length+' business detail pages, '+metadata+' metadata updates, '+urls.size+' sitemap URLs');
 const performance=performanceReport();writeFileSync('docs/performance-health.json',JSON.stringify(performance));console.log('Performance inventory: '+performance.assets.length+' assets; '+performance.assets.reduce((n,a)=>n+a.savedBytes,0)+' bytes removed by lossless JSON compaction');
}


// Enhance only the generated public homepage, after the existing SEO and town passes.
await import('./homepage.mjs');

// Store only the map fields used by home. Keep individual JSON endpoints for older browsers.
{
 const {gzipSync}=await import('node:zlib');
 const read=name=>JSON.parse(readFileSync('docs/'+name+'.json','utf8'));
 const map=read('map/projects');
 const feed=[read('search/tracking'),read('business-verification/registry'),
  {places:map.places,records:map.records.map(({id,coordinates})=>({id,coordinates}))},
  read('transportation-data'),read('community-replacements'),read('community-record-links')];
 const ids=new Set();
 for(const b of feed[1].businesses){
  if(!b.id||ids.has(b.id))throw Error('Missing or duplicate business ID: '+b.id);
  ids.add(b.id);
 }
 const payload=gzipSync(JSON.stringify(feed),{level:9});
 writeFileSync('docs/home-feed.bin',payload);
 const search='docs/search/index.html';
 writeFileSync('docs/search/projects.bin',gzipSync(readFileSync('docs/search/projects.json'),{level:9}));
 const shell=readFileSync(search,'utf8');
 if(!shell.includes('data-search-feed='))writeFileSync(search,shell.replace(/<html\b/i,'<html data-search-feed="projects.bin"'));
 const home=readFileSync('docs/index.html','utf8');
 if(!home.includes('data-home-feed='))writeFileSync('docs/index.html',home.replace(/<html\b/i,'<html data-home-feed="home-feed.bin"'));
 console.log('Compressed homepage feed',payload.length);
}
