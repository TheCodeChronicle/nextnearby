import {test} from 'node:test';
import assert from 'node:assert/strict';
import {generatedGraph,recordAbout,recordSchemaType} from './seo-structured.mjs';
test('record page markup describes subject and place, not a confirmed operating business',()=>{
 const base='https://nextnearby.onrender.com',url=base+'/businesses/example/';
 const g=generatedGraph({base,url,route:'businesses/example',title:'Example',description:'Proposed',crumbs:[['Home',base+'/'],['Example',url]],collection:true,record:{name:'Example',town:'Clayton'}});
 const p=g['@graph'][2];assert.equal(p['@type'],'WebPage');assert.equal(p.about.name,'Example');assert.equal(p.spatialCoverage.name,'Clayton, North Carolina');
 assert.equal(g['@graph'][1].itemListElement[1].position,2);assert(!JSON.stringify(g).includes('LocalBusiness'));
});
test('invalid record details omitted and collection type retained for hub',()=>{
 assert.deepEqual(recordAbout('Example',''),{});
 assert.equal(recordSchemaType('project/'+'a'.repeat(32)),'WebPage');
 assert.equal(recordSchemaType('businesses/locations/clayton'),null);
 assert.equal(generatedGraph({base:'https://example.com',url:'https://example.com/local/',route:'local',title:'Towns',description:'Browse',crumbs:[],collection:true})['@graph'][2]['@type'],'CollectionPage');
});
