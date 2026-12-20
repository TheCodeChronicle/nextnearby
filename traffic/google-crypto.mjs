import {randomBytes,createCipheriv,createDecipheriv,createHash} from 'node:crypto';
const aad=Buffer.from('NextNearby Google Search Console refresh token v1');
function key(env){
 const raw=env.NN_GOOGLE_TOKEN_KEY||'';
 if(!/^[a-fA-F0-9]{64}$/.test(raw))throw Error('Google token encryption not configured');
 return Buffer.from(raw,'hex');
}
export function seal(token,env=process.env){
 if(typeof token!=='string'||!token.length||token.length>8192)throw Error('Invalid token');
 const iv=randomBytes(12),cipher=createCipheriv('aes-256-gcm',key(env),iv);
 cipher.setAAD(aad);
 const data=Buffer.concat([cipher.update(token,'utf8'),cipher.final()]);
 return {version:1,iv:iv.toString('hex'),data:data.toString('hex'),tag:cipher.getAuthTag().toString('hex')};
}
export function unseal(value,env=process.env){
 if(value?.version!==1||!/^[a-f0-9]{24}$/.test(value.iv)||!/^[a-f0-9]{32}$/.test(value.tag)||typeof value.data!=='string'||value.data.length>16384||! /^(?:[a-f0-9]{2})+$/.test(value.data))throw Error('Invalid encrypted token');
 const decipher=createDecipheriv('aes-256-gcm',key(env),Buffer.from(value.iv,'hex'));
 decipher.setAAD(aad);decipher.setAuthTag(Buffer.from(value.tag,'hex'));
 return Buffer.concat([decipher.update(Buffer.from(value.data,'hex')),decipher.final()]).toString('utf8');
}
export function challenge(verifier){return createHash('sha256').update(verifier).digest('base64url')}
