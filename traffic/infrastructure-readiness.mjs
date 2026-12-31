import {configured} from './vault.mjs';

// Read-only, bounded probes. No private record payloads, credentials or identifiers
// are returned; a successful probe is not a disaster recovery certification.
export async function infrastructureReadiness({env=process.env,request=fetch,ownerReady=async()=>false,writes={},started=null,now=Date.now}={}){
 const ready=configured(env),checkedAt=new Date(now()).toISOString();
 let latestSavedHour=null;
 const check=async(table,select)=>{
  if(!ready)return 'not_configured';
  try{
   const url=env.NN_SUPABASE_URL.replace(/\/$/,'')+'/rest/v1/'+table+'?select='+select+'&limit=1';
   const r=await request(url,{headers:{apikey:env.NN_SUPABASE_SECRET},redirect:'error',signal:AbortSignal.timeout(5000)});
   if(!r.ok)return 'unavailable';
   const rows=await r.json();
   if(table==='nn_traffic_hourly'&&Array.isArray(rows)&&rows.length===1){
    const hour=rows[0]?.hour;
    if(typeof hour==='string'&&Number.isFinite(Date.parse(hour))&&Date.parse(hour)<=Date.parse(checkedAt))
     latestSavedHour=new Date(hour).toISOString();
   }
   return Array.isArray(rows)&&rows.length<=1?(rows.length?'reachable':'empty'):'unavailable';
  }catch{return 'unavailable'}
 };
 const snapshots=async()=>{
  if(!ready)return {status:'not_configured'};
  try{
   const url=env.NN_SUPABASE_URL.replace(/\/$/,'')+'/rest/v1/rpc/nn_snapshot_status?limit=1';
   const r=await request(url,{headers:{apikey:env.NN_SUPABASE_SECRET},redirect:'error',signal:AbortSignal.timeout(5000)});
   if(!r.ok)throw Error();
   const rows=await r.json();
   if(!Array.isArray(rows)||rows.length!==1)throw Error();
   const {daily,monthly,verified,active}=rows[0];
   const iso=v=>v===null?null:new Date(typeof v==='string'?v:NaN).toISOString();
   const data={daily:iso(daily),monthly:iso(monthly),verified:iso(verified),active};
   if(typeof active!=='boolean')throw Error();
   const ages=[data.daily,data.monthly].map(x=>x?Date.parse(checkedAt)-Date.parse(x):Infinity);
   if(ages.some(n=>n<0)||data.verified&&(data.verified>checkedAt||data.verified<data.daily||data.verified<data.monthly))throw Error();
   const status=!active?'disabled':!data.daily||!data.monthly?'missing':Math.max(...ages)>26*3600000?'stale':data.verified?'passed':'pending';
   return {...data,status};
  }catch{return {status:'unavailable'}}
 };
 const persistent=env.NN_PERSISTENT_SESSIONS==='enabled';
 const sessionConfigured=ready&&env.REPORT_KEY?.length>=32;
 const [identity,vault,traffic,google,sessions,control,snapshot]=await Promise.all([
  ready?Promise.resolve().then(ownerReady).then(ok=>ok===true?'ready':'unavailable').catch(()=> 'unavailable'):'not_configured',
  check('nn_owner_vault','updated_at'),
  check('nn_traffic_hourly','hour&order=hour.desc.nullslast'),
  check('nn_google_token','updated_at'),
  persistent&&sessionConfigured?check('nn_owner_sessions','hard_at'):'not_checked',
  persistent&&sessionConfigured?check('nn_owner_session_control','singleton'):'not_checked',snapshots()
 ]);
 const sessionStatus=!persistent?'disabled':!sessionConfigured?'not_configured':
  (sessions==='reachable'||sessions==='empty')&&control==='reachable'?'reachable':'unavailable';
 const count=k=>Number.isSafeInteger(writes[k])&&writes[k]>=0?writes[k]:null;
 const stamp=k=>typeof writes[k]==='string'&&Number.isFinite(Date.parse(writes[k]))?writes[k]:null;
 return {checkedAt,started,identity,vault,traffic,google,analytics:{latestSavedHour,stored:count('stored'),unconfirmed:count('unconfirmed'),temporary:count('temporary'),lastStored:stamp('lastStored'),lastUnconfirmed:stamp('lastUnconfirmed')},privacy:{aggregatePolicy:'off',collectionPolicy:'consent_only',edgeEligibility:'not_required_for_consent_only',legacySettingIgnored:!!env.NN_BASIC_ANALYTICS_COUNTRY},recovery:{snapshot,independentRestore:'not_verified'},session:persistent?{storage:'database',status:sessionStatus,restartRequiresLogin:sessionStatus==='reachable'?false:null,table:sessions,control,liveAcceptance:'not_verified'}:{storage:'process_memory',status:'disabled',restartRequiresLogin:true}};
}
