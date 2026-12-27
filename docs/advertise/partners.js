(()=>{
const data=/*CONFIG*/null;
if(!data){location.replace('https://nextnearby.onrender.com/advertise/'+location.hash);return}
const $=id=>document.getElementById(id),town=$('town');
for(const [id,name] of Object.entries(data.towns).sort((a,b)=>a[1].localeCompare(b[1])))town.add(new Option(name,id));
const chosen=location.hash.slice(1);
if(Object.hasOwn(data.towns,chosen))town.value=chosen;
const remaining=25-data.founders.length;
$('slots').textContent=remaining+' of 25 founding places unassigned. Approval required.';
const t=text=>window.nnTranslate?.(text)??text;
function check(){
 const taken=data.placements.some(p=>p.town===town.value);
 $('status').textContent=taken?t('Currently sponsored · waitlist only'):t('Open for review · proposed $')+(remaining?79:99)+' '+t('/ month');
 $('inquiry').querySelector('button').textContent=taken?t('Prepare waitlist request'):t('Prepare inquiry');
}
town.onchange=check;check();
window.addEventListener('nn-language-change',()=>{
 check();
 if(!$('draft').hidden)refreshDraft?.();
});
document.addEventListener('DOMContentLoaded',check);
let refreshDraft;
function draft(content,form){
 const box=$('draft');form.after(box);box.hidden=false;
 refreshDraft=()=>{
 const [subject,body]=content();
 $('message').value=body;
 $('send').href='mailto:nextnearby.privacy@proton.me?subject='+encodeURIComponent(subject)+'&body='+encodeURIComponent(body);
 };
 refreshDraft();
 box.scrollIntoView({block:'center'});
}
document.addEventListener('input',()=>$('draft').hidden=true);
$('inquiry').onsubmit=e=>{
 e.preventDefault();const url=new URL($('site').value);
 if(url.protocol!=='https:'||url.username||url.password){$('status').textContent=t('Use a public HTTPS link without credentials.');return}
 check();
 draft(()=>[t('NextNearby sponsorship')+' · '+data.towns[town.value],[t('Town:')+' '+data.towns[town.value],$('status').textContent,t('Business:')+' '+$('company').value.trim(),t('Website:')+' '+url.origin+url.pathname,t('Please contact me about the town sponsor pilot.')].join('\n')],e.target);
};
$('correction').onsubmit=e=>{
 e.preventDefault();draft(()=>[t('NextNearby listing review'),$('listing').value.trim()+'\n'+$('change').value.trim()],e.target);
};
$('file').onchange=async e=>{
 const f=e.target.files[0];if(!f)return;
 try{
 if(f.size>50000)throw Error();
 const x=JSON.parse(await f.text());
 if(x.format!=='nextnearby-partner-1'||![x.displays,x.clicks].every(n=>Number.isSafeInteger(n)&&n>=0)||![x.name,x.period].every(v=>typeof v==='string'))throw Error();
 $('stats').textContent=[x.name,x.period,x.displays+' displays',x.clicks+' clicks',x.displays?(100*x.clicks/x.displays).toFixed(1)+' clicks per 100 displays':'No display rate available'].join(' · ');
 }catch{$('stats').textContent='Choose a NextNearby campaign report.'}
};
})();