import {configured} from './vault.mjs';

// Read-only, bounded probes. No private record payloads, credentials or identifiers
// are returned; a successful probe is not a disaster recovery certification.
export async function infrastructureReadiness({env=process.env,request=fetch,ownerReady=async()=>false,writes={},started=null,now=Date.now}={}){
 const ready=configured(env),checkedAt=new Date(now()).toISOString();
 const check=async(table,select)=>{
  if(!ready)return 'not_configured';
  try{
   const url=env.NN_SUPABASE_URL.replace(/\/$/,'')+'/rest/v1/'+table+'?select='+select+'&limit=1';
   const r=await request(url,{headers:{apikey:env.NN_SUPABASE_SECRET},redirect:'error',signal:AbortSignal.timeout(5000)});
   if(!r.ok)return 'unavailable';
   const rows=await r.json();
   return Array.isArray(rows)&&rows.length<=1?(rows.length?'reachable':'empty'):'unavailable';
  }catch{return 'unavailable'}
 };
 const persistent=env.NN_PERSISTENT_SESSIONS==='enabled';
 const sessionConfigured=ready&&env.REPORT_KEY?.length>=32;
 const [identity,vault,traffic,google,sessions,control]=await Promise.all([
  ready?Promise.resolve().then(ownerReady).then(ok=>ok===true?'ready':'unavailable').catch(()=> 'unavailable'):'not_configured',
  check('nn_owner_vault','updated_at'),
  check('nn_traffic_hourly','hour'),
  check('nn_google_token','updated_at'),
  persistent&&sessionConfigured?check('nn_owner_sessions','hard_at'):'not_checked',
  persistent&&sessionConfigured?check('nn_owner_session_control','singleton'):'not_checked'
 ]);
 const sessionStatus=!persistent?'disabled':!sessionConfigured?'not_configured':
  (sessions==='reachable'||sessions==='empty')&&control==='reachable'?'reachable':'unavailable';
 const count=k=>Number.isSafeInteger(writes[k])&&writes[k]>=0?writes[k]:null;
 const stamp=k=>typeof writes[k]==='string'&&Number.isFinite(Date.parse(writes[k]))?writes[k]:null;
 return {checkedAt,started,identity,vault,traffic,google,analytics:{stored:count('stored'),unconfirmed:count('unconfirmed'),temporary:count('temporary'),lastStored:stamp('lastStored'),lastUnconfirmed:stamp('lastUnconfirmed')},privacy:{aggregatePolicy:'off',collectionPolicy:'consent_only',edgeEligibility:'not_required_for_consent_only',legacySettingIgnored:!!env.NN_BASIC_ANALYTICS_COUNTRY},recovery:{independentRestore:'not_verified'},session:persistent?{storage:'database',status:sessionStatus,restartRequiresLogin:sessionStatus==='reachable'?false:null,table:sessions,control,liveAcceptance:'not_verified'}:{storage:'process_memory',status:'disabled',restartRequiresLogin:true}};
}
