import {spawn,spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';

const script=fileURLToPath(new URL('./municipal_sync/run_municipal_sync.py',import.meta.url));
let active=false;
const runtimeProbe=spawnSync('python3',[script,'--help'],{
 shell:false,timeout:3000,maxBuffer:8192,encoding:'utf8',
 env:{PATH:process.env.PATH||'/usr/bin:/bin',PYTHONDONTWRITEBYTECODE:'1'},
 stdio:['ignore','pipe','ignore']
});
const runtimeReady=runtimeProbe.status===0&&typeof runtimeProbe.stdout==='string'&&runtimeProbe.stdout.includes('--record-history')&&runtimeProbe.stdout.includes('--write');
console.log('NN_MUNICIPAL_RUNTIME '+JSON.stringify({ready:runtimeReady}));
export function municipalExecutionStatus(){return {active,runtimeReady,enabled:runtimeReady&&process.env.NN_MUNICIPAL_EXECUTION==='enabled'}}

// Fixed executable, fixed script and fixed argument list. Never use a shell.
// Only the child receives the database credential when it needs to record results.
export function municipalImportsEnabled(){return municipalExecutionStatus().enabled&&process.env.NN_MUNICIPAL_IMPORTS==='enabled'}
export async function executeMunicipalCheck({write=false}={}){
 if(write&&!municipalImportsEnabled())return {status:403};
 if(!municipalExecutionStatus().enabled)return {status:503};
 if(active)return {status:409};
 active=true;
 try{
  const result=await new Promise(resolve=>{
   let child;
   let settled=false,output='',oversized=false,timedOut=false;
   const finish=value=>{if(settled)return;settled=true;clearTimeout(timer);resolve(value)};
   const timer=setTimeout(()=>{timedOut=true;if(child)child.kill('SIGKILL');},240000);
   try{
    child=spawn('python3',[script,...(write?['--write']:['--record-history'])],{
     shell:false,stdio:['ignore','pipe','ignore'],
     env:{PATH:process.env.PATH||'/usr/bin:/bin',PYTHONUNBUFFERED:'1',NN_SUPABASE_SECRET:process.env.NN_SUPABASE_SECRET||'',NN_MUNICIPAL_WAKE_IMPORTS:process.env.NN_MUNICIPAL_WAKE_IMPORTS||'',NN_MUNICIPAL_HARNETT_IMPORTS:process.env.NN_MUNICIPAL_HARNETT_IMPORTS||'',NN_MUNICIPAL_CLAYTON_IMPORTS:process.env.NN_MUNICIPAL_CLAYTON_IMPORTS||''}
    });
    child.on('error',()=>finish({status:503}));
    child.stdout.on('data',chunk=>{
     if(output.length+chunk.length>16384){oversized=true;child.kill('SIGKILL');return}
     output+=chunk.toString('utf8');
    });
    child.on('close',code=>{
     if(timedOut)return finish({status:504});
     if(code!==0||oversized)return finish({status:502});
     try{
      const d=JSON.parse(output.trim());
      if(d.mode!==(write?'write':'dry-run')||d.publication_allowed!==false||
       !Number.isSafeInteger(d.candidates)||d.candidates<1||d.candidates>20000||
       (write&&d.confirmed!==d.candidates))return finish({status:502});
      finish({status:200,result:{...municipalCounts(d),mode:d.mode,candidates:d.candidates,confirmed:write?d.confirmed:null,publication_allowed:false}});
     }catch{finish({status:502})}
    });
   }catch{finish({status:503})}
  });
  return result;
 }finally{active=false}
}

export function municipalCounts(d){
 const valid=n=>Number.isSafeInteger(n)&&n>=0&&n<=40000;
 const fields=['stage','category','jurisdiction','provisional_city','review_candidate','review_flags'];
 const seen=new Set();
 if(!valid(d.conflicts)||!valid(d.duplicate_groups)||!Array.isArray(d.conflict_summary)||d.conflict_summary.length>2)return {};
 const summary=[];
 let total=0;
 for(const item of d.conflict_summary){
  if(!['cumberland-energov-plans','cumberland-energov-permits'].includes(item?.source)||
    seen.has(item.source)||!valid(item.count)||!item.count||!item.fields||typeof item.fields!=='object'||Array.isArray(item.fields))return {};
  seen.add(item.source);
  const counts={};
  for(const key of fields){
   if(!Object.hasOwn(item.fields,key))continue;
   const n=item.fields[key];
   if(!valid(n)||n>item.count)return {};
   counts[key]=n;
  }
  const holds={};
  for(const key of ['source_labels_disagree_or_invalid','ineligible_version','excluded_source_status','unmapped_source_status','outside_priority_categories']){
   const n=item.holds?.[key];
   if(valid(n)&&n>0&&n<=item.count)holds[key]=n;
  }
  summary.push({source:item.source,count:item.count,fields:counts,holds});
  total+=item.count;
 }
 return total===d.conflicts?{...(valid(d.postal_review)?{postal_review:d.postal_review}:{}),conflicts:total,duplicate_rows:d.duplicate_groups,conflict_summary:summary}:{};
}
