import {test} from 'node:test';import assert from 'node:assert/strict';import {normalizeTip,validDecision,boundedJson} from './community-tips.mjs';import {Readable} from 'node:stream';
const towns={apex:'Apex'},row={town:'apex',kind:'opening',subject:'Public Shop',source:'https://example.com/news'};
test('valid submission has deterministic fingerprint and no personal fields',()=>{const a=normalizeTip(row,towns);assert.equal(a.fingerprint.length,64);assert.equal(a.fingerprint,normalizeTip({...row,subject:'public shop'},towns).fingerprint);assert.equal(normalizeTip({...row,email:'a@example.com'},towns),null)});
test('reject unsafe or unknown fields',()=>{for(const change of [{source:'http://example.com'},{source:'https://user:secret@example.com'},{town:'unknown'},{website:'bot'},{subject:'<script>'},{kind:'other'}])assert.equal(normalizeTip({...row,...change},towns),null)});
test('review is limited to explicit nonpublishing decisions',()=>{const id='12345678-1234-1234-1234-123456789abc';assert.equal(validDecision({id,status:'reviewed'}),true);assert.equal(validDecision({id,status:'published'}),false)});
test('body limits',async()=>{assert.equal(await boundedJson(Readable.from([Buffer.from('12345')]),4),null);assert.deepEqual(await boundedJson(Readable.from([Buffer.from('{"a":1}')])),{a:1})});

test('reject private and credential-bearing source links',()=>{for(const source of ['https://example.com/?access_token=placeholder','https://example.com:8443/news','https://example.internal/news'])assert.equal(normalizeTip({...row,source},towns),null)});

test('marketing links deduplicate without losing evidence identifiers',()=>{const a=normalizeTip({...row,source:'https://example.com/news?id=2'},towns);const b=normalizeTip({...row,source:'https://example.com/news?id=2&utm_source=sample#top'},towns);assert.equal(a.fingerprint,b.fingerprint);assert.notEqual(a.fingerprint,normalizeTip({...row,source:'https://example.com/news?id=3'},towns).fingerprint)});
test('reject malformed links and oversized normalized sources',()=>{for(const source of ['https://example.com/ne\nws','https://example.com/'+ 'é'.repeat(170)])assert.equal(normalizeTip({...row,source},towns),null)});
