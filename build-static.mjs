import {readFileSync,writeFileSync,readdirSync} from 'node:fs';
import {join} from 'node:path';
const host=process.env.RENDER_EXTERNAL_HOSTNAME||'nextnearby.onrender.com';
if(!/^[a-z0-9-]+\.onrender\.com$/.test(host))throw Error('Invalid host');
const base='https://'+host;
function build(dir){
 for(const file of readdirSync(dir,{withFileTypes:true})){
  const path=join(dir,file.name);
  if(file.isDirectory()){build(path);continue}
  if(!/\.(html|css|js|xml|txt|json|webmanifest)$/.test(path))continue;
  const before=readFileSync(path,'utf8');
  const source=path==='docs/fuquay-varina/index.html'
    ?before.replaceAll('href="/common/modules/iCalendar/iCalendar.aspx?feed=calendar&amp;catID=14"','href="https://www.fuquay-varina.org/calendar.aspx"'):before;
  const after=source.replaceAll('https://thecodechronicle.github.io/wake-watch/',base+'/')
    .replaceAll('/wake-watch/','/')
    .replaceAll("'https://thecodechronicle.github.io'","'"+base+"'")
    .replace(/\/\* legacy-start \*\/[\s\S]*?\/\* legacy-end \*\//g,'');
  if(after!==before)writeFileSync(path,after);
 }
}
build('docs');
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
patch('docs/index.html','</footer>','<p data-nn-partner><a href="advertise/">Advertise with us</a> · <a href="advertise/#claim">Claim a listing</a></p>');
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
