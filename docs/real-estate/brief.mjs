export function summarize(rows,town){
 const selected=rows.filter(r=>r.town===town);
 const groups={homes:0,business:0,other:0},stages=new Map();
 for(const r of selected){groups[Object.hasOwn(groups,r.group)?r.group:'other']++;const stage=String(r.stage||'Unknown');stages.set(stage,(stages.get(stage)||0)+1);}
 return {selected,groups,dateConflicts:selected.filter(r=>r.date_conflict===true).length,stages:[...stages].sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0]))};
}
if(typeof document!=='undefined'){
 const el=id=>document.getElementById(id),town=el('re-town'),status=el('re-status'),report=el('re-report');
 const add=(parent,tag,content)=>{const n=document.createElement(tag);n.textContent=content;parent.append(n);return n};
 let rows=[];
 function draw(){
  report.hidden=!town.value;if(!town.value)return;
  const d=summarize(rows,town.value);el('re-title').textContent=town.value+' · Community brief';status.textContent=d.selected.length+' published records · retrieved '+new Date().toLocaleDateString()+'.';
  for(const id of ['re-counts','re-stages','re-projects'])el(id).replaceChildren();
  for(const [key,label] of [['homes','Housing'],['business','Commercial'],['other','Other development']])add(el('re-counts'),'p',label+': '+d.groups[key]);
  if(d.dateConflicts)add(el('re-counts'),'p',d.dateConflicts+' records have conflicting milestone dates.');
  for(const [name,n] of d.stages)add(el('re-stages'),'p',name+': '+n);
  for(const r of d.selected){const a=add(el('re-projects'),'article','');add(a,'h4',String(r.name||'Unnamed record'));add(a,'p',String(r.stage||'Unknown')+' · '+String(r.group||'other'));if(r.date_conflict)add(a,'p','Milestone dates conflict in the source record; timeline unconfirmed.');if(r.description)add(a,'p',String(r.description));try{const u=new URL(r.record_source);if(u.protocol==='https:'&&!u.username&&!u.password){const link=add(a,'a','Official record');link.href=u.href;link.rel='noreferrer';}}catch{}}
 }
 town.addEventListener('change',draw);el('re-print').addEventListener('click',()=>window.print());
 fetch('/search/projects.json',{credentials:'same-origin'}).then(r=>{if(!r.ok)throw Error();return r.json()}).then(data=>{if(!Array.isArray(data))throw Error();rows=data;for(const name of [...new Set(rows.map(r=>r.town).filter(x=>typeof x==='string'&&x))].sort((a,b)=>a.localeCompare(b))){const o=add(town,'option',name);o.value=name;}status.textContent='Choose a community to view its published development records.';}).catch(()=>{status.textContent='Public records unavailable. Please try again later.';town.disabled=true;});
}
