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
  const after=before.replaceAll('https://thecodechronicle.github.io/wake-watch/',base+'/')
    .replaceAll('/wake-watch/','/')
    .replaceAll("'https://thecodechronicle.github.io'","'"+base+"'")
    .replace(/\/\* legacy-start \*\/[\s\S]*?\/\* legacy-end \*\//g,'');
  if(after!==before)writeFileSync(path,after);
 }
}
build('docs');
writeFileSync('docs/robots.txt','User-agent: *\nAllow: /\nSitemap: '+base+'/sitemap.xml\n');
console.log('NextNearby published at',base);
