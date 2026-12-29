import test from 'node:test';
import assert from 'node:assert/strict';
import {httpsOrigin} from './hosting.mjs';
test('accept explicit HTTPS origin and normalize trailing slash',()=>{
 assert.equal(httpsOrigin('https://example.com/','https://fallback.example'),'https://example.com');
 assert.equal(httpsOrigin(undefined,'https://fallback.example'),'https://fallback.example');
});
test('reject unsafe or ambiguous origins',()=>{
 for(const value of ['', 'http://example.com','https://user:pass@example.com','https://example.com/path','https://example.com/?x=1','https://example.com/#x','*']){
  assert.throws(()=>httpsOrigin(value,'https://fallback.example'));
 }
});
