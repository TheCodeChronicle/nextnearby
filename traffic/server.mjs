import http from 'node:http';
import {timingSafeEqual} from 'node:crypto';
import {readFileSync} from 'node:fs';

const origins=new Set(['https://thecodechronicle.github.io','https://nextnearby.onrender.com']);
const dashboard=readFileSync(new URL('./dashboard.html',import.meta.url));
const key=Buffer.from(process.env.REPORT_KEY||'');
const started=new Date().toISOString();
const pages=new Set(JSON.parse(readFileSync(new URL('./pages.json',import.meta.url))));
const listings=JSON.parse(readFileSync(new URL('./listings.json',import.meta.url)));
let minute=0,used=0;
const rows=new Map();
function record(body){
  const {event,page,via,screen='unknown',item=''}=JSON.parse(body);
  if(!['small','medium','large','unknown'].includes(screen)||typeof item!=='string')return false;
  const listing=event==='outbound'&&page==='business-verification'&&Object.hasOwn(listings,item)?item:'';
  if(!pages.has(page)||typeof via!=='string'||via.length>100)return false;
  const domain=/^(?:[a-z0-9-]{1,63}\.)+[a-z]{2,24}$/;
  if(event==='entry'||event==='outbound'){
    if(!domain.test(via)&&!(event==='entry'&&via==='direct'))return false;
  }else if(event==='view'){
    if(!['internal','entry','restored','reload'].includes(via))return false;
  }else if(event==='internal'){
    if(!pages.has(via))return false;
  }else if(event==='town'){
    if(!['business-verification','map','search'].includes(page)||!pages.has(via))return false;
  }else if(event==='leave'){
    if(!['0-9s','10-59s','1-4m','5m+'].includes(via))return false;
  }else return false;
  const at=new Date().toISOString();
  const slot=JSON.stringify([at.slice(0,13),event,page,via,screen,listing]);
  if(!rows.has(slot)&&rows.size>=20000)return false;
  rows.set(slot,(rows.get(slot)||0)+1);
  console.log('NN_TRAFFIC '+JSON.stringify({at,event,page,via,screen,listing}));
  return true;
}
function handle(req,res){
  res.setHeader('Cache-Control','no-store');
  res.setHeader('X-Content-Type-Options','nosniff');
  res.setHeader('Referrer-Policy','no-referrer');
  res.setHeader('Content-Security-Policy',"default-src 'none'; connect-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'");
  const end=(s,b='')=>{res.writeHead(s);res.end(b)};
  if(req.method==='GET'&&req.url==='/health')return end(200,'ok');
  if(req.method==='GET'&&req.url==='/'){
    res.setHeader('Content-Type','text/html; charset=utf-8');return end(200,dashboard);
  }
  if(req.method==='POST'&&req.url==='/report'){
    const supplied=Buffer.from((req.headers.authorization||'').replace(/^Bearer /,''));
    if(key.length<32||supplied.length!==key.length||!timingSafeEqual(key,supplied))return end(401);
    res.setHeader('Content-Type','application/json');
    return end(200,JSON.stringify({started,listings,rows:Array.from(rows,([s,n])=>{
      const [hour,event,page,via,screen,item]=JSON.parse(s);
      return [hour,event,page,via,n,screen,item];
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
    try{end(record(raw)?204:400)}catch{end(400)}
  });
}
http.createServer(handle).listen(Number(process.env.PORT||10000),'0.0.0.0');
