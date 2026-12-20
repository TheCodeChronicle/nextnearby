import {configured,vault} from './vault.mjs';
import http from 'node:http';
import {timingSafeEqual} from 'node:crypto';
import {readFileSync} from 'node:fs';

const origins=new Set(['https://thecodechronicle.github.io','https://nextnearby.onrender.com']);
const dashboard=readFileSync(new URL('./dashboard.html',import.meta.url));
const key=Buffer.from(process.env.REPORT_KEY||'');
const started=new Date().toISOString();
const pages=new Set(JSON.parse(readFileSync(new URL('./pages.json',import.meta.url))));
const listings=JSON.parse(readFileSync(new URL('./listings.json',import.meta.url)));
const partners=JSON.parse(readFileSync(new URL('./partners.json',import.meta.url)));
async function sandbox(req,res){
 const secret=process.env.STRIPE_TEST_SECRET||'';
 const fail=s=>{res.writeHead(s);res.end()};
 if(!/^sk_test_[a-zA-Z0-9]+$/.test(secret))return fail(503);
 try{
 const body=new URLSearchParams({mode:'payment',success_url:'https://nextnearby-traffic.onrender.com/?sandbox=returned',cancel_url:'https://nextnearby-traffic.onrender.com/?sandbox=cancelled',
 'line_items[0][price_data][currency]':'usd','line_items[0][price_data][product_data][name]':'TEST ONLY · NextNearby founding sponsor month','line_items[0][price_data][unit_amount]':'7900','line_items[0][quantity]':'1'});
 const result=await fetch('https://api.stripe.com/v1/checkout/sessions',{method:'POST',headers:{Authorization:'Bearer '+secret},body,redirect:'error',signal:AbortSignal.timeout(8000)});
 const data=await result.json();
 if(!result.ok||data.livemode!==false||!data.id.startsWith('cs_test_')||!data.url.startsWith('https://checkout.stripe.com/'))return fail(502);
 res.writeHead(200,{'Content-Type':'application/json'});res.end(JSON.stringify({url:data.url}));
 }catch{fail(502)}
}
let minute=0,used=0;
const rows=new Map();
function record(body,geo){
  const country=/^[A-Z]{2}$/.test(geo||'')&&geo!=='XX'?geo:'unknown';
  const {event,page,via,screen='unknown',item='',consent}=JSON.parse(body);
  if(consent!==1)return false;
  if(!['small','medium','large','unknown'].includes(screen)||typeof item!=='string')return false;
  const listing=event==='outbound'&&page==='business-verification'&&Object.hasOwn(listings,item)?item:'';
  if(!pages.has(page)||typeof via!=='string'||via.length>100)return false;
  const domain=/^(?:[a-z0-9-]{1,63}\.)+[a-z]{2,24}$/;
  if(event==='sponsor_display'||event==='sponsor_click'){
    const p=partners.placements.find(x=>x.id===via&&x.town===page);
    if(!p||JSON.parse(body).sponsorConsent!==1)return false;
    const at=new Date().toISOString(),slot=JSON.stringify([at.slice(0,13),event,page,via,'unknown','','unknown']);
    if(!rows.has(slot)&&rows.size>=20000)return false;
    rows.set(slot,(rows.get(slot)||0)+1);
    console.log('NN_TRAFFIC '+JSON.stringify({at,event,page,via}));return true;
  }
  if(event==='entry'||event==='outbound'){
    if(!domain.test(via)&&!(event==='entry'&&via==='direct'))return false;
  }else if(event==='view'){
    if(!['internal','entry','restored','reload'].includes(via))return false;
  }else if(event==='internal'){
    if(!pages.has(via))return false;
  }else if(event==='browser'){
    if(!['first','returning'].includes(via))return false;
  }else if(event==='town'){
    if(!['business-verification','map','search'].includes(page)||!pages.has(via))return false;
  }else if(event==='leave'){
    if(!['0-9s','10-59s','1-4m','5m+'].includes(via))return false;
  }else return false;
  const at=new Date().toISOString();
  const slot=JSON.stringify([at.slice(0,13),event,page,via,screen,listing,country]);
  if(!rows.has(slot)&&rows.size>=20000)return false;
  rows.set(slot,(rows.get(slot)||0)+1);
  console.log('NN_TRAFFIC '+JSON.stringify({at,event,page,via,screen,listing,country}));
  return true;
}
function handle(req,res){
  res.setHeader('Cache-Control','no-store');
  res.setHeader('X-Content-Type-Options','nosniff');
  res.setHeader('Referrer-Policy','no-referrer');
  res.setHeader('Content-Security-Policy',"default-src 'none'; connect-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'");
  const end=(s,b='')=>{res.writeHead(s);res.end(b)};
  if(req.method==='GET'&&req.url==='/health')return end(200,'ok');
  if((req.method==='GET'||req.method==='HEAD')&&['/','/dashboard.html','/dashboard'].includes(req.url.split('?')[0])){
    res.writeHead(200,{'Content-Type':'text/html; charset=utf-8','Content-Disposition':'inline','Content-Length':dashboard.length});
    return res.end(req.method==='HEAD'?undefined:dashboard);
  }
  if(req.method==='POST'&&['/report','/sandbox','/town-health','/vault'].includes(req.url)){
    const supplied=Buffer.from((req.headers.authorization||'').replace(/^Bearer /,''));
    if(key.length<32||supplied.length!==key.length||!timingSafeEqual(key,supplied))return end(401);
    if(req.url==='/vault')return vault(req,res);
    if(req.url==='/town-health'){
      fetch('https://nextnearby.onrender.com/town-health.json',{signal:AbortSignal.timeout(8000),redirect:'error'})
        .then(async r=>{if(!r.ok)throw Error();const data=await r.json();res.setHeader('Content-Type','application/json');end(200,JSON.stringify(data))})
        .catch(()=>end(502));
      return;
    }
    if(req.url==='/sandbox')return sandbox(req,res);
    res.setHeader('Content-Type','application/json');
    return end(200,JSON.stringify({started,listings,partners,cloud:configured(process.env),rows:Array.from(rows,([s,n])=>{
      const [hour,event,page,via,screen,item,country]=JSON.parse(s);
      return [hour,event,page,via,n,screen,item,country];
    })}));
  }
  if(req.method!=='POST'||!['/check','/event'].includes(req.url))return end(404);
  if(!origins.has(req.headers.origin)||!/^text\/plain(?:;|$)/i.test(req.headers['content-type']||''))return end(403);
  res.setHeader('Access-Control-Allow-Origin',req.headers.origin);
  if(req.url==='/check')return end(204);
  const now=Math.floor(Date.now()/60000);
  if(now!==minute){minute=now;used=0}
  if(++used>3000)return end(429);
  let raw='',size=0;
  req.on('data',part=>{size+=part.length;if(size<=512)raw+=part});
  req.on('end',()=>{
    if(size>512)return end(413);
    try{end(record(raw,req.headers["cf-ipcountry"])?204:400)}catch{end(400)}
  });
}
http.createServer(handle).listen(Number(process.env.PORT||10000),'0.0.0.0');
