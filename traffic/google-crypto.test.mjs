import {test} from 'node:test';
import assert from 'node:assert/strict';
import {randomBytes} from 'node:crypto';
import {seal,unseal,challenge} from './google-crypto.mjs';
test('token encryption round trip and randomized ciphertext',()=>{
 const env={NN_GOOGLE_TOKEN_KEY:randomBytes(32).toString('hex')};
 const token='synthetic-test-token';
 const first=seal(token,env),second=seal(token,env);
 assert.equal(unseal(first,env),token);
 assert.notEqual(first.iv,second.iv);
 assert.notEqual(first.data,second.data);
 assert.ok(!JSON.stringify(first).includes(token));
 const bad={...first,tag:(first.tag[0]==='0'?'1':'0')+first.tag.slice(1)};
 assert.throws(()=>unseal(bad,env));
 assert.throws(()=>unseal(first,{NN_GOOGLE_TOKEN_KEY:randomBytes(32).toString('hex')}));
 assert.throws(()=>seal(token,{}));
 assert.throws(()=>unseal({...first,version:2},env));
});
test('PKCE challenge matches RFC 7636 example',()=>{
 assert.equal(challenge('dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk'),'E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM');
});
