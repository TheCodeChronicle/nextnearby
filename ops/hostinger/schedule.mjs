// Independent scheduler. Invoke from private cron environment; no secrets in command arguments.
import {hosting} from '../../hosting-config.mjs';
const jobs={
 google:{path:'/google/scheduled',key:'NN_GOOGLE_SCHEDULER_KEY',flag:'NN_GOOGLE_SCHEDULER'},
 municipal:{path:'/municipal-sync/scheduled',key:'NN_MUNICIPAL_SCHEDULER_KEY',flag:'NN_MUNICIPAL_SCHEDULER'},
 maintenance:{path:'/autocare/scheduled',key:'NN_MUNICIPAL_SCHEDULER_KEY',flag:'NN_MUNICIPAL_SCHEDULER'}
};
const name=process.argv[2];
if(!Object.hasOwn(jobs,name))throw Error('Choose google, municipal or maintenance');
const job=jobs[name];
const deployment=hosting();
if(deployment.ownerOrigin!=='https://owner.explorenextnearby.com')throw Error('Independent scheduler requires new owner domain');
if(process.env.NN_INDEPENDENT_SCHEDULER!=='enabled'||process.env[job.flag]!=='enabled')throw Error('Scheduling disabled');
const secret=process.env[job.key];
if(!secret||secret.length<32)throw Error('Scheduler credentials unavailable');
try{
 const r=await fetch(deployment.ownerOrigin+job.path,{method:'POST',headers:{Authorization:'Bearer '+secret},redirect:'error',signal:AbortSignal.timeout(120000)});
 if(!r.ok)throw Error('HTTP '+r.status);
 const body=await r.json();
 const valid={municipal:['success'],maintenance:['saved','already_checked'],google:['success','not_due']};
 if(!valid[name].includes(body?.status))throw Error('Job did not confirm completion');
 if(name==='google'&&body.history!=='ok')throw Error('History unavailable');
 console.log(new Date().toISOString(),name,body.status);
}catch(e){console.error(new Date().toISOString(),name,'request failed');process.exitCode=1}
