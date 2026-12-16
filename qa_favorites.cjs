// Offline regression for the shared favorites code and storage failure handling.
const assert=require("node:assert/strict");
const fs=require("node:fs");
const vm=require("node:vm");
const data=new Map();
let full=false;
const env={window:{},localStorage:{
 getItem:key=>data.get(key)??null,
 setItem(key,value){
  if(full&&key==="nextnearby-reviewed-v1")throw Error("No space");
  data.set(key,value);
 },
 removeItem:key=>data.delete(key)
}};
for(const file of ["favorites","update-summary"]){
 vm.runInNewContext(fs.readFileSync(__dirname+"/docs/"+file+".js","utf8"),env);
}
const favorites=env.window.NextNearbyFavorites;
const updates=env.window.NextNearbyUpdates;
const id="1".repeat(32);
const row={id,name:"Example",town:"Cary",stage:"proposed"};
const next={...row,stage:"approved",opening_source:"https://example.com/"};
function changes(r){
 const seen=JSON.parse(data.get("nextnearby-reviewed-v1"));
 return updates.saved(new Map([[id,r]]),favorites.read(),seen)[0].changes.length;
}
favorites.toggle(id,row,true);
assert.equal(changes(row),0);
assert.equal(changes(next),2);
favorites.toggle(id,next,true);
assert.equal(changes(next),2);
favorites.toggle(id,null,false);
assert.equal(favorites.has(id),false);
favorites.toggle(id,next,true);
assert.equal(changes(next),0);
full=true;
assert.throws(()=>favorites.toggle(id,null,false));
assert.equal(favorites.has(id),true);
assert.equal(changes(next),0);
assert.throws(()=>favorites.toggle("2".repeat(32),row,true));
console.log("Immediate tracking, idempotent save, re-save and rollback passed");
