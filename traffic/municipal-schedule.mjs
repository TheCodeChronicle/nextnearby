// Daily scheduling policy. Durable claim must be atomic and unique per Eastern day.
// No network calls or production writes occur until the caller explicitly enables scheduling.
const eastern=new Intl.DateTimeFormat('en-US',{timeZone:'America/New_York',year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hourCycle:'h23'});
export function scheduleWindow(now=new Date(),independent=false){
 const parts=Object.fromEntries(eastern.formatToParts(now).map(p=>[p.type,p.value]));
 return {day:parts.year+'-'+parts.month+'-'+parts.day,due:Number(parts.hour)*60+Number(parts.minute)>=(independent?180:450)};
}
export async function scheduledImport({enabled=false,ready=false,independent=false,now=new Date(),claim,execute,finish}={}){
 if(!enabled||!ready)return {status:'disabled'};
 const {day,due}=scheduleWindow(now,independent);
 if(!due)return {status:'not_due',day};
 if(typeof claim!=='function'||typeof execute!=='function'||typeof finish!=='function')throw new Error('Incomplete scheduler configuration');
 const acquired=await claim(day);
 if(acquired!==true)return {status:'not_claimed',day};
 let outcome;
 try{
  const r=await execute();
  outcome=r?.status===200&&r.result?.mode==='write'&&r.result?.publication_allowed===false&&Number.isSafeInteger(r.result.candidates)&&r.result.candidates>0&&r.result.confirmed===r.result.candidates?'success':'failed';
 }catch{outcome='failed'}
 // A failed or interrupted attempt is not retried automatically on the same day.
 await finish(day,outcome);
 return {status:outcome,day};
}
