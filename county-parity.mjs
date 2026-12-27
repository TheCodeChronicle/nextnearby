import {readFileSync} from 'node:fs';
export function checkCountyPages(read=path=>readFileSync(path,'utf8')){
 const {counties,municipalities}=JSON.parse(read('nc-municipalities.json'));
 const places=Object.entries(municipalities);
 if(counties.length!==100||new Set(counties).size!==100||!places.length)throw Error('Incomplete county roster');
 const expected=new Map(counties.map(c=>[c,new Set()]));
 for(const [id,[,,,parts]] of places){
  if(!parts.length||new Set(parts).size!==parts.length)throw Error('Invalid county membership '+id);
  for(const c of parts){
   if(!expected.has(c))throw Error('Unknown county for '+id);
   expected.get(c).add(id);
  }
 }
 let count=0;
 for(const [county,ids] of expected){
  for(const prefix of ['docs','docs/es']){
   const file=prefix+'/counties/'+county.toLowerCase().replaceAll(' ','-')+'/index.html';
   const html=read(file);
   const found=Array.from(html.matchAll(/<article\b[^>]*\sid="(nc-[^"]+)"/g),m=>m[1]);
   if(found.length!==ids.size||new Set(found).size!==ids.size||found.some(id=>!ids.has(id)))throw Error('Municipality mismatch in '+file);
  }
  count+=ids.size;
 }
 return {municipalities:places.length,memberships:count,counties:counties.length};
}
