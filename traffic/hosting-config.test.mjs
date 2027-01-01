import {test} from 'node:test';
import assert from 'node:assert/strict';
import {hosting} from '../hosting-config.mjs';
test('legacy deployments retain their configured addresses',()=>{
 const h=hosting({});
 assert.equal(h.publicOrigin,'https://nextnearby.onrender.com');
 assert.equal(h.googleCallback,'https://nextnearby-traffic.onrender.com/google/callback');
});
test('new deployment uses only the approved public origin',()=>{
 const h=hosting({NN_PUBLIC_ORIGIN:'https://explorenextnearby.com',NN_OWNER_ORIGIN:'https://owner.explorenextnearby.com'});
 assert.deepEqual(h.publicOrigins,['https://explorenextnearby.com','https://www.explorenextnearby.com']);
 assert.equal(h.googleCallback,'https://owner.explorenextnearby.com/google/callback');
});
test('unapproved origins fail closed',()=>{
 for(const value of ['http://explorenextnearby.com','https://explorenextnearby.com.evil.example','https://explorenextnearby.com/path','https://explorenextnearby.com/','https://evil.example']){
  assert.throws(()=>hosting({NN_PUBLIC_ORIGIN:value}),/Invalid public origin/);
  assert.throws(()=>hosting({NN_OWNER_ORIGIN:value}),/Invalid owner origin/);
 }
});
