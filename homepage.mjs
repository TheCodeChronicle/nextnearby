import {readFileSync,writeFileSync,mkdirSync,existsSync} from 'node:fs';
const file='docs/index.html',html=readFileSync(file,'utf8');
const read=p=>JSON.parse(readFileSync('docs/'+p,'utf8'));
const rows=read('business-verification/registry.json').businesses;
const today=new Intl.DateTimeFormat('sv-SE',{timeZone:'America/New_York'}).format(new Date());
const verified=r=>r.status==='open'&&r.label==='Verified open'&&r.match==='Independent business evidence'&&r.review_due===false&&/^https:\/\//.test(r.source)&&/^\d{4}-\d\d-\d\d$/.test(r.verified)&&r.verified<=today&&Date.parse(today)-Date.parse(r.verified)<=90*86400000;
const picks=[];
mkdirSync('docs/open-badges',{recursive:true});
for(const r of rows){
 if(!/^[a-z0-9-]+$/.test(r.id))continue;
 const ok=verified(r),url='/businesses/'+r.id+'/';
 const detail='docs'+url+'index.html';
 if(!existsSync(detail))continue;
 if(ok||['coming_soon','under_review','approved'].includes(r.status))
  picks.push({name:r.name,town:r.town,status:r.status,url,date:r.verified,source:ok?r.source:null});
 const text=ok?'✓ Verified open · '+r.verified:'Check listing';
 writeFileSync('docs/open-badges/'+r.id+'.svg','<svg xmlns="http://www.w3.org/2000/svg" width="260" height="58" role="img"><title>NextNearby</title><rect width="260" height="58" rx="12" fill="#0b1524"/><g font-family="sans-serif" font-size="15" font-weight="bold" x="14"><text x="14" y="22" fill="white">NextNearby</text><text x="14" y="44" fill="#40d9b0">'+text+'</text></g></svg>');
 if(ok){
  const page=readFileSync(detail,'utf8');
  if(!page.includes('data-open-proof'))writeFileSync(detail,page.replace('</main>','<p data-open-proof><a href="/#opening-badge">✓ Verified open · '+r.verified+'</a></p></main>'));
 }
}
const seen=new Set();
for(const e of read('updates/events.json').sort((a,b)=>b.date.localeCompare(a.date))){
 if(seen.has(e.id)||e.date>today)continue;
 seen.add(e.id);
 const status=String(e.stage).toLowerCase().replaceAll(' ','_');
 if(!['approved','under_review'].includes(status)||!/^\w{32}$/.test(e.id)||picks.some(x=>x.key===e.id))continue;
 picks.push({name:e.name,town:e.town,status,date:e.date,key:e.id,url:e.detail?'/project/'+e.id+'/':'/search/#project='+e.id});
}
writeFileSync('docs/home-picks.json',JSON.stringify(picks.sort((a,b)=>String(b.date).localeCompare(String(a.date)))));
if(!html.includes('/home-experience.js')){
 const out=html.replace('</head>','<link rel="stylesheet" href="/home-experience.css"></head>').replace('</body>','<script defer src="/home-experience.js"></script></body>');
 if(!out.includes('/home-experience.js'))throw Error('Homepage injection failed');
 writeFileSync(file,out);
}
