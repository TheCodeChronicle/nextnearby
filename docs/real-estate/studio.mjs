import '/artwork/category.js';

const stages={
 open:['Reported open','Apertura informada'],coming_soon:['Coming soon','Próxima apertura'],
 approved:['Approved','Aprobado'],proposed:['Proposed','Propuesta'],announced:['Announced','Anunciado'],
 under_review:['Under review','En revisión'],under_construction:['Under construction','En construcción'],
 completed:['Completed','Finalizado']
};
export function studio(rows){
 const byId=id=>document.getElementById(id);
 const town=byId('re-town'),select=byId('studio-record'),canvas=byId('studio-image');
 const save=byId('studio-save'),share=byId('studio-share'),link=byId('studio-source');
 const layout=document.createElement('select');
 const label=document.createElement('label');
 layout.id='studio-layout';label.htmlFor=layout.id;label.textContent='Image format';
 layout.add(new Option('Square','1080'));layout.add(new Option('Portrait','1350'));
 select.after(label,layout);layout.onchange=draw;
 const ctx=canvas.getContext('2d');
 const tr=(en,es)=>document.documentElement.lang==='es'?es:en;
 let businesses=[],records=[],version=0,file;
 function refresh(){
  select.length=1;
  records=[...businesses,...rows].filter(r=>r.town===town.value&&/^https:\/\//.test(r.record_source)&&r.name&&
   !r.date_conflict&&Object.hasOwn(stages,r.stage)&&!(r.stage==='open'&&!r.business));
  for(const [i,r] of records.entries()){
   const o=new Option([r.name,r.location||r.number,tr(...stages[r.stage])].filter(Boolean).join(' · '),String(i));
   o.translate=false;select.add(o);
  }
  draw();
 }
 async function draw(){
  const run=++version;
  canvas.hidden=save.hidden=share.hidden=link.hidden=true;
  file=null;
  const r=records[select.value];if(!r)return;
  canvas.height=Number(layout.value);
  const offset=canvas.height-1080;
  const src=new URL(r.record_source);
  link.href=src.href;link.hidden=false;
  const img=new Image();
  img.src=NextNearbyArtwork.path(NextNearbyArtwork.category(r));
  await img.decode().catch(()=>{});
  if(run!==version)return;
  ctx.fillStyle='#092e39';ctx.fillRect(0,0,1080,canvas.height);
  if(img.naturalWidth){
   const width=(608+offset)*img.naturalWidth/img.naturalHeight;
   ctx.drawImage(img,(1080-width)/2,0,width,608+offset);
  }
  ctx.translate(0,offset);
  const fade=ctx.createLinearGradient(0,160,0,608);
  fade.addColorStop(0,'#092e3911');fade.addColorStop(1,'#092e39');
  ctx.fillStyle=fade;ctx.fillRect(0,0,1080,608);
  function line(str,y,size,color='#ffffff'){
   ctx.font='bold '+size+'px system-ui';ctx.fillStyle=color;
   ctx.fillText(str,64,y,950);
  }
  ctx.fillStyle='#092e39';ctx.fillRect(0,32,380,90);
  line('NextNearby.',94,46,'#91f3d6');
  const category=r.business?tr('Business','Negocio'):r.group==='homes'?tr('Housing','Vivienda'):r.group==='business'?tr('Commercial','Comercio'):tr('Development','Desarrollo');
  const status=tr(...stages[r.stage]);
  line(r.town+'  /  '+category,530,42,'#91f3d6');
  const words=r.name.split(' '),lines=[''];
  ctx.font='bold 68px system-ui';
  for(const word of words){
   if(lines.length<3&&lines.at(-1)&&ctx.measureText(lines.at(-1)+' '+word).width>940)lines.push('');
   lines[lines.length-1]=(lines.at(-1)+' '+word).trim();
  }
  lines.forEach((s,i)=>line(s,632+i*80,68));
  line(status,890,50,'#ffcf86');
  line(src.hostname+(r.business?'  ·  '+tr('Checked ','Consulta ')+r.verified:''),969,32);
  line('nextnearby.onrender.com   /   '+tr('Illustration','Ilustración'),1030,30,'#91f3d6');
  canvas.setAttribute('aria-label',[r.town,category,r.name,status,src.hostname].join(' · '));
  canvas.hidden=false;
  canvas.toBlob(blob=>{
   if(!blob||run!==version)return;
   file=new File([blob],'NextNearby-'+r.town+'.png',{type:'image/png'});
   save.hidden=false;share.hidden=!navigator.canShare?.({files:[file]});
  });
 }
 save.onclick=()=>{
  if(!file)return;
  const a=document.createElement('a');a.href=URL.createObjectURL(file);a.download=file.name;a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),30000);
 };
 share.onclick=async()=>{try{await navigator.share({files:[file],url:link.href})}catch{share.hidden=true}};
 select.onchange=draw;town.addEventListener('change',refresh);
 window.addEventListener('nn-language-change',()=>{const id=select.value;refresh();select.value=id;draw()});
 refresh();
 byId('studio').addEventListener('toggle',async function load(){
  if(!this.open||businesses.length)return;
  try{
   const response=await fetch('/business-verification/registry.json');
   if(!response.ok)return;
   const data=await response.json();
   businesses=data.businesses.filter(b=>!b.review_due&&b.verified).map(b=>({...b,business:true,stage:b.status,record_source:b.source}));
   const old=records[select.value];refresh();
   if(old&&records.includes(old)){select.value=String(records.indexOf(old));draw()}
  }catch{ /* Development records remain available offline. */ }
 });
}
