import {test} from 'node:test';
import assert from 'node:assert/strict';
import {randomBytes} from 'node:crypto';
import {sessionStore} from './owner-session-store.mjs';
function fixture(){
 let time=Date.now();const rows=new Map(),id=randomBytes(32).toString('base64url');
 const env={NN_SUPABASE_URL:'https://isolatedtest01.supabase.co',NN_SUPABASE_SECRET:'sb_secret_'+randomBytes(20).toString('hex'),NN_OWNER_SESSION_KEY:randomBytes(32).toString('hex')};
 const request=async(url,opts)=>{
  const u=new URL(url),h=u.searchParams.get('session_hash')?.slice(3),rev=u.searchParams.get('revision')?.slice(3);
  if(opts.method==='POST'){const r=JSON.parse(opts.body);rows.set(r.session_hash,r);return Response.json([r])}
  const r=rows.get(h);
  if(opts.method==='GET')return Response.json(r?[r]:[]);
  if(opts.method==='PATCH'){if(!r||String(r.revision)!==rev)return Response.json([]);const next=JSON.parse(opts.body);rows.set(h,next);return Response.json([next])}
  if(opts.method==='DELETE'){rows.delete(h);return Response.json(r?[r]:[])}
  throw Error('Unexpected operation');
 };
 const make=(over={})=>sessionStore({env,request,now:()=>time,...over});
 const entry={stage:'active',csrf:'synthetic-proof',access:'synthetic-token',factor:'synthetic-factor',until:time+900000,hard:time+3300000,checked:time};
 return {id,rows,make,entry,env,tick:n=>time+=n};
}
test('encrypted active session round-trip across store instances, no raw cookie or token stored',async()=>{
 const f=fixture();await f.make().create(f.id,f.entry);
 const raw=JSON.stringify([...f.rows]);assert.ok(!raw.includes(f.id)&&!raw.includes(f.entry.access)&&!raw.includes(f.entry.csrf));
 assert.deepEqual(await f.make().read(f.id),{entry:f.entry,revision:1});
});
test('revision guards and revocation prevent stale updates',async()=>{
 const f=fixture(),s=f.make();await s.create(f.id,f.entry);
 assert.equal(await s.update(f.id,f.entry,1),true);assert.equal(await s.update(f.id,f.entry,1),false);
 await s.revoke(f.id);assert.equal(await s.read(f.id),null);assert.equal(await s.update(f.id,f.entry,2),false);
});
test('expiration, wrong key, altered ciphertext and challenge records fail closed',async()=>{
 const f=fixture(),s=f.make();await assert.rejects(s.create(f.id,{...f.entry,stage:'challenge'}));
 await s.create(f.id,f.entry);
 await assert.rejects(f.make({env:{...f.env,NN_OWNER_SESSION_KEY:randomBytes(32).toString('hex')}}).read(f.id));
 const row=[...f.rows.values()][0],original=row.sealed;row.sealed=(original[0]==='A'?'B':'A')+original.slice(1);
 await assert.rejects(s.read(f.id));row.sealed=original;
 f.tick(900000);assert.equal(await s.read(f.id),null);
});
test('missing independent key disables persistent store',()=>{
 const f=fixture();assert.throws(()=>f.make({env:{...f.env,NN_OWNER_SESSION_KEY:''}}));
});
