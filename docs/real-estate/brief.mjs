export function summarize(rows,town){
 const selected=rows.filter(r=>r.town===town);
 const groups={homes:0,business:0,other:0},stages=new Map();
 for(const r of selected){groups[Object.hasOwn(groups,r.group)?r.group:'other']++;const stage=String(r.stage||'Unknown');stages.set(stage,(stages.get(stage)||0)+1);}
 return {selected,groups,dateConflicts:selected.filter(r=>r.date_conflict===true).length,stages:[...stages].sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0]))};
}
if(typeof document!=='undefined'){
 const el=id=>document.getElementById(id),town=el('re-town'),status=el('re-status'),report=el('re-report');
 const add=(parent,tag,content)=>{const n=document.createElement(tag);n.textContent=content;parent.append(n);return n};
 const compare=el('re-compare');
 const params=new URLSearchParams(location.search);
 let rows=[];
 function draw(){
  report.hidden=!town.value;if(!town.value)return;
  const d=summarize(rows,town.value);el('re-title').textContent=town.value+' · Community brief';status.textContent=d.selected.length+' published records · retrieved '+new Date().toLocaleDateString()+'.';
  for(const id of ['re-counts','re-stages','re-projects'])el(id).replaceChildren();
  for(const [key,label] of [['homes','Housing'],['business','Commercial'],['other','Other development']])add(el('re-counts'),'p',label+': '+d.groups[key]);
  const url=new URL(location.href);
  url.searchParams.set('town',town.value);
  url.searchParams.delete('compare');
  if(compare.value&&compare.value!==town.value){
   url.searchParams.set('compare',compare.value);
   const other=summarize(rows,compare.value);
   const table=add(el('re-counts'),'table','');
   table.style.cssText='width:100%;table-layout:fixed;overflow-wrap:anywhere;text-align:start';
   add(table,'caption','Published records by community');
   const tr=add(table,'tr','');
   for(const label of ['Category',town.value,compare.value])add(tr,'th',label).scope='col';
   for(const [name,a,b] of [['Housing',d.groups.homes,other.groups.homes],['Commercial',d.groups.business,other.groups.business],['Other development',d.groups.other,other.groups.other],['Date conflicts',d.dateConflicts,other.dateConflicts]]){
    const row=add(table,'tr','');add(row,'th',name).scope='row';add(row,'td',a);add(row,'td',b);
   }
  }
  history.replaceState(null,'',url);
  add(el('re-counts'),'a','Link to this brief').href=url.href;
  if(d.dateConflicts)add(el('re-counts'),'p',d.dateConflicts+' records have conflicting milestone dates.');
  for(const [name,n] of d.stages)add(el('re-stages'),'p',name+': '+n);
  for(const r of d.selected){const a=add(el('re-projects'),'article','');add(a,'h4',String(r.name||'Unnamed record'));add(a,'p',String(r.stage||'Unknown')+' · '+String(r.group||'other'));if(r.date_conflict)add(a,'p','Milestone dates conflict in the source record; timeline unconfirmed.');if(r.description)add(a,'p',String(r.description));try{const u=new URL(r.record_source);if(u.protocol==='https:'&&!u.username&&!u.password){const link=add(a,'a','Official record');link.href=u.href;link.rel='noreferrer';}}catch{}}
 }
 compare.addEventListener('change',draw);town.addEventListener('change',draw);el('re-print').addEventListener('click',()=>window.print());
 fetch('/search/projects.json',{credentials:'same-origin'}).then(r=>{if(!r.ok)throw Error();return r.json()}).then(data=>{if(!Array.isArray(data))throw Error();rows=data;import('./studio.mjs').then(m=>m.studio(rows)).catch(()=>{el('studio').hidden=true});for(const name of [...new Set(rows.map(r=>r.town).filter(x=>typeof x==='string'&&x))].sort((a,b)=>a.localeCompare(b))){const o=add(town,'option',name);o.value=name;compare.append(o.cloneNode(true));}status.textContent='Choose a community to view its published development records.';town.value=params.get('town')||'';compare.value=params.get('compare')||'';draw();}).catch(()=>{status.textContent='Public records unavailable. Please try again later.';town.disabled=true;});
}
