// Private server-side storage; never send service keys to the browser.
export function performanceStore(request=fetch,env=process.env){
 const base=new URL(env.NN_SUPABASE_URL);
 if(base.protocol!=='https:'||!env.NN_SUPABASE_SECRET)throw Error('Performance storage not configured');
 const url=base.origin+'/rest/v1/nn_performance_checks';
 const headers={apikey:env.NN_SUPABASE_SECRET,'Content-Type':'application/json'};
 async function call(query,method='GET',body){
  const r=await request(url+query,{method,headers:{...headers,Prefer:'return=minimal,resolution=ignore-duplicates'},redirect:'error',signal:AbortSignal.timeout(5000),...(body?{body:JSON.stringify(body)}:{})});
  if(!r.ok)throw Error('Performance storage unavailable');
  if(method==='GET')return r.json();
 }
 return {
  async read(now){const cutoff=new Date(now-30*86400000).toISOString();let rows=[];for(let offset=0;offset<9000;offset+=500){const batch=await call('?select=checked_at,pages&checked_at=gte.'+encodeURIComponent(cutoff)+'&order=checked_at.desc&limit=500&offset='+offset);if(!Array.isArray(batch))throw Error('Invalid history');rows.push(...batch.map(r=>({checked:r.checked_at,pages:r.pages})));if(batch.length<500)return rows;}throw Error('History limit exceeded');},
  async append(value){await call('?on_conflict=checked_at','POST',{checked_at:value.checked,pages:value.pages.map(({path,status,responseMs,valid})=>({path,status,responseMs,...(typeof valid==='boolean'?{valid}:{})}))});},
  async prune(now){await call('?checked_at=lt.'+encodeURIComponent(new Date(now-30*86400000).toISOString()),'DELETE');}
 };
}
export function summarizePerformance(history,now=Date.now()){
 const groups=new Map();for(const h of history){const ts=Date.parse(h.checked);if(!Number.isFinite(ts)||ts>now||ts<now-30*86400000)continue;const day=new Intl.DateTimeFormat('sv-SE',{timeZone:'America/New_York'}).format(new Date(ts));const group=groups.get(day)||{day,checks:0,total:0,available:0,slow:0,responseSum:0};group.checks++;for(const p of h.pages){group.total++;if(p.status===200&&p.valid!==false){group.available++;group.responseSum+=p.responseMs;if(p.responseMs>2000)group.slow++;}}groups.set(day,group);}
 return [...groups.values()].sort((a,b)=>b.day.localeCompare(a.day)).map(({responseSum,...g})=>({...g,availability:g.total?Math.round(10000*g.available/g.total)/100:null,meanMs:g.available?Math.round(responseSum/g.available):null}));
}
export function incidentChanges(current,previous){
 if(!previous)return [];
 const good=p=>p&&p.status===200&&p.valid!==false;
 return current.pages.flatMap(p=>{const old=previous.pages.find(x=>x.path===p.path);return old&&good(old)!==good(p)?[{path:p.path,kind:good(p)?'recovered':'incident'}]:[]});
}
