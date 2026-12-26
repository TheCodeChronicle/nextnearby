import test from 'node:test';
import assert from 'node:assert/strict';
import {headTags,metaTags,canonicals,isNoindex} from './seo-head.mjs';
const page=(head,body='')=>'<html><head>'+head+'</head><body>'+body+'</body></html>';
test('canonical attribute order, casing and whitespace',()=>{
 const h=page("<LINK HREF = 'https://nextnearby.onrender.com/test/' REL = 'Canonical'>");
 assert.equal(canonicals(h).length,1);
 assert.equal(canonicals(h)[0].href,'https://nextnearby.onrender.com/test/');
});
test('unquoted and reordered metadata',()=>{
 const h=page("<meta content='Useful > description' NAME = description><meta content='Example' PROPERTY='OG:TITLE'>");
 assert.equal(metaTags(h,'name','description')[0].content,'Useful > description');
 assert.equal(metaTags(h,'property','og:title').length,1);
});
test('comment, script and body tags do not count',()=>{
 const h=page('<!-- <link rel="canonical" href="/fake/"> --><script>let x=\'<meta name="description">\';</script>','<meta name="description">');
 assert.equal(canonicals(h).length,0);
 assert.equal(metaTags(h,'name','description').length,0);
});
test('robots directives in either attribute order',()=>{
 for(const tag of ["<meta content='follow, NOINDEX' name='robots'>","<meta name=googlebot content=none>","<META NAME=ROBOTS CONTENT='noindex,follow'>"])
  assert.equal(isNoindex(page(tag)),true);
 for(const tag of ["<meta name=robots content=index>","<meta name=description content=noindex>","<meta name=robots content=notnoindex>"])
  assert.equal(isNoindex(page(tag)),false);
});
test('duplicate canonicals remain visible for audit',()=>{
 assert.equal(canonicals(page('<link rel=canonical href=/a/><link href="/b/" rel="canonical">')).length,2);
});
test('attribute name boundaries are respected',()=>{
 assert.equal(metaTags(page('<meta data-name=description content=wrong>'),'name','description').length,0);
 assert.equal(canonicals(page('<link data-rel=canonical href=/fake/>')).length,0);
});
test('first attribute wins',()=>{
 assert.equal(headTags(page('<meta name=description NAME=robots>'),'meta')[0].name,'description');
});
