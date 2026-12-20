// Render only independently published milestones and observed changes for the exact project ID.
const names={proposed:"Proposal",under_review:"Under review",approved:"Approval",construction_start:"Construction start",completed:"Completion"};
const monthPattern=/^\d{4}-(0[1-9]|1[0-2])$/;
const dayPattern=/^\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$/;
const stageLabel=s=>String(s||"unknown").replaceAll("_"," ");
export function projectTimeline(id,milestones,history,{asOf,esc}){
 const reported=Object.entries(milestones[id]||{}).filter(([key,month])=>Object.hasOwn(names,key)&&typeof month==="string"&&monthPattern.test(month)&&month<=asOf.slice(0,7)).sort((a,b)=>a[1].localeCompare(b[1]));
 const observed=(Array.isArray(history[id])?history[id]:[]).filter(e=>e.id===id&&typeof e.date==="string"&&dayPattern.test(e.date)&&e.date<=asOf&&["Record added","Recorded status changed"].includes(e.event)).sort((a,b)=>b.date.localeCompare(a.date));
 const list=items=>"<ol>"+items.join("")+"</ol>";
 const monthText=month=>new Intl.DateTimeFormat("en-US",{year:"numeric",month:"long",timeZone:"UTC"}).format(new Date(month+"-01T00:00:00Z"));
 return '<section aria-label="Development timeline" class="nn-project-timeline"><h2>Development timeline</h2><p>Only documented milestones are shown. Missing stages are not inferred. Completion does not establish a business opening.</p><h3>Reported milestone months</h3>'+(reported.length?list(reported.map(([key,month])=>'<li><time datetime="'+esc(month)+'">'+esc(monthText(month))+'</time> — '+esc(names[key])+'</li>')):'<p>No reliable milestone dates are published for this record.</p>')+'<h3>Tracker observations</h3><p>These dates describe changes observed in the tracker, not necessarily official decision dates.</p>'+(observed.length?list(observed.slice(0,30).map(e=>'<li><time datetime="'+esc(e.date)+'">'+esc(e.date)+'</time> — '+esc(e.event)+(e.event==="Recorded status changed"?' · '+esc(stageLabel(e.previous_stage))+' → '+esc(stageLabel(e.stage)):'')+'</li>')):'<p>No archived observations for this record yet.</p>')+(observed.length>30?'<p>Showing the latest 30 observations.</p>':'')+'</section>';
}
