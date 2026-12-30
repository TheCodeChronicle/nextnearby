// NN-SEO-25. Compare equal, non-overlapping spans of daily samples. An absent row is unknown, not zero.
const DAY=86400000,PERIODS=[7,14,30,60,90];
const shift=(day,n)=>new Date(Date.parse(day)+n*DAY).toISOString().slice(0,10);
const valid=d=>typeof d==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(d)&&Number.isFinite(Date.parse(d))&&shift(d,0)===d;
function span(rows,from,to){
 const inside=rows.filter(r=>r.day>=from&&r.day<=to).sort((a,b)=>a.day.localeCompare(b.day));
 return {from,to,length:(Date.parse(to)-Date.parse(from))/DAY+1,stored:inside.length,
  pageDays:inside.filter(r=>r.pages?.length).length,
  queryDays:inside.filter(r=>r.queries?.length).length,rows:inside};
}
function totals(rows,key){
 const out=new Map();
 for(const row of rows)for(const x of row[key]||[]){
  const t=out.get(x.name)||{clicks:0,impressions:0,weighted:0,best:null,latest:null,series:[]};
  t.clicks+=x.clicks;t.impressions+=x.impressions;t.weighted+=x.position*x.impressions;
  if(x.impressions){t.best=t.best===null?x.position:Math.min(t.best,x.position);t.latest=x.position}
  t.series.push([row.day,x.clicks,x.impressions,x.position]);out.set(x.name,t);
 }
 for(const t of out.values()){t.ctr=t.impressions?100*t.clicks/t.impressions:null;t.position=t.impressions?t.weighted/t.impressions:null;delete t.weighted;}
 return out;
}
import {daysBefore,BACKFILL_DAYS,SETTLE_DAYS,EMPTY_FINAL_DAYS} from './seo-history.mjs';
// Why dates in the 90-day window have no saved row, grouped into consecutive ranges.
export function gaps(stored,now=Date.now()){
 const have=new Set((Array.isArray(stored)?stored:[]).map(r=>r?.day)),out=[];
 for(let n=SETTLE_DAYS+BACKFILL_DAYS-1;n>=SETTLE_DAYS;n--){
  const day=daysBefore(now,n);if(have.has(day))continue;
  const reason=n<=EMPTY_FINAL_DAYS?'recent: not collected yet, or Google has no final figures':'not collected yet';
  const prior=out.at(-1);
  if(prior&&prior.reason===reason&&shift(prior.to,1)===day){prior.to=day;prior.days++}
  else out.push({from:day,to:day,days:1,reason});
 }
 return out;
}
export function status(now,before){
 if(!before)return 'new';
 if(!now)return 'missing';
 // Ignore tiny samples; one or two extra views are not a trend.
 if(now.impressions+before.impressions<20)return 'steady';
 const volume=now.impressions>=before.impressions*1.2?1:now.impressions<=before.impressions*0.8?-1:0;
 const rank=before.position-now.position>=1?1:now.position-before.position>=1?-1:0;
 if(volume*rank<0)return 'mixed';
 return volume+rank>0?'rising':volume+rank<0?'declining':'steady';
}
export function advice(kind,now,state){
 if(state==='missing')return 'Check this item in Search Console. It may only have dropped below the saved top 50.';
 if(!now||now.impressions<20)return null;
 if(state==='declining')return 'Check that the page loads and is indexed, and that its information is current.';
 if(now.position>10&&now.position<=20)return 'Close to the first page. Add useful, sourced detail and internal links.';
 if(now.position<=10&&now.ctr<1)return kind==='pages'?'Seen often but rarely clicked. Make the title and description more specific.':'Seen often but rarely clicked. Review the title of the matching page.';
 return null;
}
export function compare(stored,options={}){
 const rows=(Array.isArray(stored)?stored:[]).filter(r=>valid(r?.day)).sort((a,b)=>a.day.localeCompare(b.day));
 if(!rows.length)return {stored:0,available:[],current:null};
 const last=rows.at(-1).day;
 const out={stored:rows.length,first:rows[0].day,last,collected:rows.map(r=>r.collected_at).filter(Boolean).sort().at(-1),
  available:PERIODS.filter(n=>span(rows,shift(last,1-n),last).stored===n),current:null};
 let from,to;
 if(valid(options.from)&&valid(options.to)&&options.from<=options.to&&Date.parse(options.to)-Date.parse(options.from)<90*DAY)({from,to}=options);
 else if(out.available.includes(options.days)){to=last;from=shift(last,1-options.days)}
 else return out;
 const now=span(rows,from,to),before=span(rows,shift(from,-now.length),shift(from,-1));
 out.comparable=now.stored===now.length&&before.stored===before.length;
 // A stored date may have totals but no publishable search terms, or vice versa.
 out.canCompare={};
 for(const kind of ['queries','pages']){
  const field=kind==='pages'?'pageDays':'queryDays';
  const ready=out.comparable&&now[field]===now.length&&before[field]===before.length;
  out.canCompare[kind]=ready;
  const a=totals(now.rows,kind),b=ready?totals(before.rows,kind):new Map();
  out[kind]=[...new Set([...a.keys(),...b.keys()])].map(name=>{
   const current=a.get(name)||null,previous=b.get(name)||null,state=ready?status(current,previous):null;
   return {name,current,previous,status:state,advice:advice(kind,current,state)};
  }).sort((x,y)=>(y.current?.impressions||0)-(x.current?.impressions||0)||(y.previous?.impressions||0)-(x.previous?.impressions||0)).slice(0,50);
 }
 const {rows:_a,...current}=now,{rows:_b,...previous}=before;
 return {...out,current,previous};
}
