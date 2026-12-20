import {test} from 'node:test';import assert from 'node:assert/strict';import vm from 'node:vm';import {readFileSync} from 'node:fs';const ctx=vm.createContext({});vm.runInContext(readFileSync(new URL('./docs/business-watchlist.js',import.meta.url),'utf8'),ctx);
test('deduplicate and reject unsafe ids',()=>assert.equal(JSON.stringify(ctx.nnBusinessRead('["a","a","../x",null,"b"]')),'["a","b"]'));
test('toggle independent business identifiers',()=>{assert.equal(JSON.stringify(ctx.nnBusinessToggle(['a'],'b')),'["a","b"]');assert.equal(JSON.stringify(ctx.nnBusinessToggle(['a'],'a')),'[]');assert.throws(()=>ctx.nnBusinessToggle([],'../x'));});
test('malformed storage recovers',()=>assert.equal(ctx.nnBusinessRead('{').length,0));
