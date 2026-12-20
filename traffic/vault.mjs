import {randomUUID} from 'node:crypto';

const limit=5000000;
const validId=s=>typeof s==='string'&&/^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/.test(s);
export function encrypted(raw){
 if(typeof raw!=='string'||raw.length>limit)return false;
 try{
 const data=JSON.parse(raw);
 return data.version===1&&typeof data.iv==='string'&&/^[0-9a-f]{24}$/.test(data.iv)&&typeof data.data==='string'&&data.data.length>=32&&data.data.length%2===0&&/^[0-9a-f]+$/.test(data.data)&&JSON.stringify({version:1,iv:data.iv,data:data.data})===raw;
 }catch{return false}
}
export function configured(env){
 return /^https:\/\/[a-z0-9]{10,40}\.supabase\.co\/?$/.test(env.NN_SUPABASE_URL||'')&&/^sb_secret_[A-Za-z0-9_-]{16,}$/.test(env.NN_SUPABASE_SECRET||'');
}
export async function sync(input,env=process.env,request=fetch){
 if(!configured(env))return [503];
 const base=env.NN_SUPABASE_URL.replace(/\/$/,'')+'/rest/v1/nn_owner_vault';
 const headers={apikey:env.NN_SUPABASE_SECRET,'Content-Type':'application/json'};
 const options={headers,redirect:'error',signal:AbortSignal.timeout(15000)};
 if(input?.op==='read'){
 const r=await request(base+'?id=eq.1&select=revision,payload,updated_at',options);
 if(!r.ok)return [502];
 const rows=await r.json();
 if(!Array.isArray(rows)||rows.length>1)return [502];
 if(!rows.length)return [200,{revision:null}];
 const {revision,payload,updated_at}=rows[0];
 if(!validId(revision)||!encrypted(payload))return [502];
 return [200,{revision,payload,updated_at}];
 }
 if(input?.op!=='save'||!encrypted(input.payload)||(input.base!==null&&!validId(input.base)))return [400];
 const revision=randomUUID(),first=input.base===null;
 const body={revision,payload:input.payload,updated_at:new Date().toISOString()};
 if(first)body.id=1;
 headers.Prefer='return=representation';
 const url=base+(first?'?select=revision':'?id=eq.1&revision=eq.'+input.base+'&select=revision');
 const r=await request(url,{...options,method:first?'POST':'PATCH',body:JSON.stringify(body)});
 if(r.status===409)return [409];
 if(!r.ok)return [502];
 const rows=await r.json();
 if(!Array.isArray(rows)||rows.length!==1||rows[0].revision!==revision)return [409];
 return [200,{revision}];
}
export async function vault(req,res){
 const reply=(status,result={})=>{res.writeHead(status,{'Content-Type':'application/json'});res.end(JSON.stringify(result))};
 if(!configured(process.env))return reply(503);
 if(!/^application\/json(?:;|$)/i.test(req.headers['content-type']||''))return reply(415);
 try{
 let size=0,chunks=[];
 for await(const part of req){size+=part.length;if(size>limit+512)return reply(413);chunks.push(part)}
 let input;try{input=JSON.parse(Buffer.concat(chunks).toString())}catch{return reply(400)}
 reply(...await sync(input));
 }catch{reply(502)}
}
