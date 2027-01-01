// NN-SEO-30/31. Alerts and a report from already stored data. Never calls Google.
import {compare} from './seo-compare.mjs';
const DAY=86400000,site='https://nextnearby.onrender.com';
const bound=(v,low,high,fallback)=>Number.isFinite(v)?Math.min(high,Math.max(low,v)):fallback;
// Pages that had an indexed verdict and no longer do; kept until they pass again.
export function lostPages(prior,urls,checked){
 const lost=new Map((prior?.lost||[]).map(x=>[x.path,x]));
 const before=new Map([...(prior?.inventory||[]),...(prior?.urls||[])].map(x=>[x.path,x.verdict]));
 for(const x of urls||[]){
  if(x.status!==200||!x.verdict)continue;
  if(x.verdict==='PASS')lost.delete(x.path);
  else if(before.get(x.path)==='PASS')lost.set(x.path,{path:x.path,since:checked});
 }
 return [...lost.values()].slice(-100);
}
function sum(rows,from,to){
 let clicks=0,impressions=0,weighted=0;
 for(const r of rows)if(r.day>=from&&r.day<=to)for(const x of r.pages||[]){clicks+=x.clicks;impressions+=x.impressions;weighted+=x.position*x.impressions}
 return {clicks,impressions,ctr:impressions?100*clicks/impressions:null,position:impressions?weighted/impressions:null};
}
export function insights({snapshot,history,renew=false,scheduled=false,audit,now=Date.now()},options={}){
 const days=[1,7,30].includes(options.days)?options.days:7;
 const drop=bound(options.drop,10,90,30),minimum=bound(options.minimum,20,100000,100);
 const alerts=[],add=(id,severity,title,detail)=>alerts.push({id,severity,title,detail});
 if(renew)add('auth','high','Google needs reconnecting','Google rejected the saved authorization.');
 if(!scheduled)add('schedule','low','Automatic sync is off','Data refreshes only when the dashboard or a manual run asks for it.');
 if(!snapshot)add('snapshot','high','No indexing snapshot','The saved indexing check could not be read.');
 else{
  if(!(now-Date.parse(snapshot.checked)<DAY))add('stale','high','Indexing check is out of date','Last successful save: '+(snapshot.checked||'unknown')+'.');
  const map=snapshot.sitemap;
  if(map?.errors>0)add('sitemap','high','Google reports sitemap errors',map.errors+' error(s).');
  for(const x of snapshot.lost||[])add('lost:'+x.path,'high','Page no longer has an indexed verdict',x.path);
  for(const x of snapshot.urls||[]){
   const kind=x.diagnostic?.kind;
   if(kind==='fetch')add('fetch:'+x.path,'high','Google could not fetch a page',x.path+' ('+x.fetch+')');
   if(kind==='canonical')add('canonical:'+x.path,'medium','Canonical address differs',x.path);
  }
 }
 metadataAlerts(audit,add);
 const report={days,current:null,previous:null,pages:[],keywords:[]};
 if(!history)add('history','high','Search history unavailable','The history table could not be read.');
 else if(!history.length)add('history','high','No search history saved','Use Collect now in the history section.');
 else{
  const last=history.map(r=>r.day).sort().at(-1);
  if(now-Date.parse(last)>8*DAY)add('history','medium','Search history is behind','Newest saved Google day: '+last+'.');
  const view=compare(history,days===1?{from:last,to:last}:{days});
  if(view.current){
   const {from,to}=view.current;
   const pageDays=view.current.pageDays;
   if(pageDays===view.current.length)report.current={from,to,...sum(history,from,to)};
   else add('pageCoverage','medium','Page totals unavailable',pageDays+' of '+view.current.length+' days have page details. Check the selected property and dates in Search Console.');
   if(view.canCompare.pages){
    const p={from:view.previous.from,to:view.previous.to,...sum(history,view.previous.from,view.previous.to)};
    report.previous=p;
    const c=report.current;
    // Daily figures are too noisy to alert on.
    if(days>1&&p.impressions>=minimum){
     const fell=(a,b)=>b>0&&100*(b-a)/b>=drop;
     if(fell(c.impressions,p.impressions))add('impressions','medium','Search appearances fell',p.impressions+' to '+c.impressions+' in saved top pages.');
     if(fell(c.clicks,p.clicks)&&p.clicks>=10)add('clicks','medium','Google clicks fell',p.clicks+' to '+c.clicks+' in saved top pages.');
     if(c.impressions>=minimum&&fell(c.ctr,p.ctr))add('ctr','low','Click-through rate fell',p.ctr.toFixed(1)+'% to '+c.ctr.toFixed(1)+'%.');
    }
   }
   const top=list=>(list||[]).filter(x=>x.current).slice(0,10).map(x=>({name:x.name,clicks:x.current.clicks,impressions:x.current.impressions,position:x.current.position,status:x.status}));
   report.pages=top(view.pages);report.keywords=top(view.queries);
  }
 }
 const inventory=snapshot?.inventory||[];
 report.indexing={sitemap:snapshot?.inventoryTotal??null,inspected:inventory.length,indexed:inventory.filter(x=>x.verdict==='PASS').length};
 report.lastCheck=snapshot?.checked||null;
 const order={high:0,medium:1,low:2};
 alerts.sort((a,b)=>order[a.severity]-order[b.severity]);
 return {alerts:alerts.slice(0,50),total:alerts.length,report,text:markdown(report,alerts)};
}
// Metadata findings from the published build audit. undefined means not requested; null means unreadable.
function metadataAlerts(audit,add){
 if(audit===undefined)return;
 if(!Array.isArray(audit?.issues)||!audit.bilingual){add('audit','low','Metadata audit unavailable','The published page audit could not be read.');return}
 const group=(id,title,rows)=>{if(rows.length)add(id,'medium',title,rows.length+' finding(s), including '+rows.slice(0,3).map(x=>x.route+' ('+x.issue+')').join('; ')+'.')};
 group('metadata','Titles or descriptions are missing',audit.issues.filter(x=>/^Missing (title|description)$/.test(x.issue)));
 group('language','Language tags need fixing',audit.bilingual.issues||[]);
 group('spanish','Spanish descriptions need attention',audit.bilingual.metadata||[]);
 const untranslated=audit.bilingual.untranslatedEnglish;
 if(untranslated>0)add('untranslated','low','English pages without a Spanish page',untranslated+' of '+audit.bilingual.english+' English sitemap pages.');
}
function markdown(r,alerts){
 const figures=x=>x?x.from+' to '+x.to+': '+x.clicks+' clicks, '+x.impressions+' impressions, '+(x.ctr===null?'no':x.ctr.toFixed(1)+'%')+' CTR, average position '+(x.position===null?'unavailable':x.position.toFixed(1)):'Unavailable — incomplete daily page data';
 const rows=list=>list.length?list.map(x=>'- '+String(x.name).replace(/[\r\n<>\[\]]/g,' ')+': '+x.clicks+' clicks, '+x.impressions+' impressions'):['- None saved'];
 return ['# NextNearby '+({1:'daily',7:'weekly',30:'monthly'})[r.days]+' SEO report','','Totals cover only the top 50 pages saved per day, not the whole site.','',
  '## Performance','Current: '+figures(r.current),'Previous: '+figures(r.previous),'',
  '## Indexing','Inspected '+r.indexing.inspected+' of '+(r.indexing.sitemap??'unknown')+' sitemap URLs; '+r.indexing.indexed+' had an indexed verdict. This is a sample, not a sitewide index count.','Last check: '+(r.lastCheck||'unknown'),'',
  '## Alerts',...(alerts.length?alerts.slice(0,30).map(a=>'- ['+a.severity+'] '+a.title+': '+a.detail):['- None']),'',
  '## Top pages',...rows(r.pages),'','## Top searches',...rows(r.keywords),''].join('\n');
}
