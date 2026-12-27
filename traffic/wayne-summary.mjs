// Aggregate-only view. Never relay database response bodies or archive content.
export async function wayneSummary(env,request=fetch){
 if(!env.NN_SUPABASE_URL||!env.NN_SUPABASE_SECRET)throw Error('Unavailable');
 const response=await request(new URL('/rest/v1/rpc/nn_wayne_archive_summary',env.NN_SUPABASE_URL),{
  method:'POST',headers:{apikey:env.NN_SUPABASE_SECRET,'Content-Type':'application/json'},
  body:'{}',redirect:'error',signal:AbortSignal.timeout(6000)
 });
 if(!response.ok)throw Error('Unavailable');
 const {archives,bytes,review,policy,unmatched,lastSync,outcome}=await response.json();
 if(![archives,bytes,review,policy,unmatched].every(v=>Number.isSafeInteger(v)&&v>=0)||policy>unmatched||unmatched>review||
    (lastSync===null ? outcome!==null||review!==0 :
     typeof lastSync!=='string'||!Number.isFinite(Date.parse(lastSync))||!archives||!['inserted','duplicate'].includes(outcome)))
   throw Error('Invalid summary');
 return {archives,bytes,review,policy,unmatched,lastSync:lastSync===null?null:new Date(lastSync).toISOString(),outcome};
}
