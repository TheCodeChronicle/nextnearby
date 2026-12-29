import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const html=readFileSync(new URL('./dashboard.html',import.meta.url),'utf8');
const block=html.slice(html.indexOf('async function ownerFetch(path,options)'),html.indexOf('async function submitAuth(path,form,data)'));
function harness(){
 let t=100000,locks=0,requests=0,fail=null;
 const events={};
 const notice={};
 const document={getElementById:()=>notice,visibilityState:'visible',addEventListener:(n,f)=>events[n]=f};
 const ctx=vm.createContext({token:'proof',locking:false,expiresAt:t+3300000,lastInput:t,lastPing:t,authTimer:null,touchPending:false,idle:900000,Date:{now:()=>t},document,window:{addEventListener:(n,f)=>events[n]=f},clearTimeout:()=>{},setTimeout:()=>1,lockOwner:()=>{locks++;ctx.token=''},sendAuth:async()=>{requests++;if(fail)throw fail;},fetch:async()=>({status:200})});
 vm.runInContext(block,ctx);
 return {ctx,events,notice,advance:n=>t+=n,locks:()=>locks,requests:()=>requests,fail:e=>fail=e};
}
test('no unsupported authenticator app scheme; paste and OTP autofill available',()=>{
 assert.doesNotMatch(html,/googleauthenticator:\/\//);
 assert.match(html,/autocomplete="one-time-code"/);
 assert.match(html,/id="pasteAuthenticator"/);
});
test('two-minute background restore does not lock; fifteen-minute idle still locks',async()=>{
 const h=harness();
 h.ctx.document.visibilityState='hidden';h.advance(120000);h.events.visibilitychange();
 assert.equal(h.locks(),0);
 h.ctx.document.visibilityState='visible';h.events.pageshow({persisted:true});
 await Promise.resolve();assert.equal(h.locks(),0);assert.equal(h.requests(),1);
 h.ctx.document.visibilityState='hidden';h.advance(900000);h.ctx.document.visibilityState='visible';h.events.visibilitychange();
 assert.equal(h.locks(),1);
});
test('network errors preserve session; explicit 401 locks',async()=>{
 const h=harness();h.fail(new TypeError('network interrupted'));
 await h.ctx.checkOwnerSession();assert.equal(h.locks(),0);
 h.fail(Object.assign(new Error('unauthorized'),{status:401}));
 await h.ctx.checkOwnerSession();assert.equal(h.locks(),1);
});
test('absolute expiry still locks on return',()=>{
 const h=harness();h.ctx.expiresAt=100001;h.advance(2);h.events.pageshow({persisted:true});assert.equal(h.locks(),1);
});

test('paste button uses a distinct high contrast secondary style',()=>{
 const css=html.match(/#authCard button\.auth-app-link\{([^}]+)\}/)?.[1];
 assert.ok(css);
 assert.match(css,/background:#101f2f/);
 assert.match(css,/color:#67e4c4/);
 assert.match(css,/opacity:1/);
 const luminance=hex=>{const rgb=hex.match(/../g).map(x=>parseInt(x,16)/255).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4);return .2126*rgb[0]+.7152*rgb[1]+.0722*rgb[2]};
 assert.ok((luminance('67e4c4')+.05)/(luminance('101f2f')+.05)>=4.5);
});

test('activity dismisses idle warning but cannot extend absolute expiration',()=>{
 const h=harness();h.advance(845000);h.ctx.scheduleOwnerLock();
 assert.equal(h.notice.hidden,false);assert.match(h.notice.textContent,/Tap/);
 h.ctx.noteActivity();assert.equal(h.notice.hidden,true);
 h.ctx.expiresAt=h.ctx.Date.now()+50000;h.ctx.noteActivity();
 assert.equal(h.notice.hidden,false);assert.match(h.notice.textContent,/Save/);
 h.advance(50000);h.ctx.noteActivity();assert.equal(h.locks(),1);
});
