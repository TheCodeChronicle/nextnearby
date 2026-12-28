const test=require("node:test"),assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path");
const art=require("./docs/artwork/category.js");
const manifest=require("./docs/artwork/manifest.json");
test("approved illustrations have valid WebP headers and declared sizes",()=>{
 assert.equal(Object.keys(manifest).length,16);
 for(const [key,item] of Object.entries(manifest)){
  const data=fs.readFileSync(path.join(__dirname,"docs/artwork",item.file));
  assert.equal(data.toString("ascii",0,4),"RIFF");assert.equal(data.toString("ascii",8,12),"WEBP");
  assert.equal(data.length,item.bytes);assert.equal(item.type,"illustration");assert.equal(art.path(key),"/artwork/"+item.file);
 }
 assert.ok(Object.values(manifest).reduce((sum,x)=>sum+x.bytes,0)<210000);
});
test("separate housing, fitness, civic and business illustrations",()=>{
 for(const [record,expected] of [
 [{name:"Oak Ridge Single-Family Homes",group:"homes"},"single-family"],[{name:"0 E Barbee St Townhomes",group:"homes"},"townhome"],[{name:"River Apartments",group:"homes"},"apartment"],[{name:"Unnamed subdivision",group:"homes"},"construction"],
 [{name:"Planet Fitness"},"gym"],[{name:"Community Park"},"park"],[{name:"Creek Greenway"},"park"],[{name:"Elementary School"},"school"],[{name:"NC 55 Road Widening"},"roadwork"],[{name:"Chick-fil-A"},"restaurant"],[{name:"Publix"},"grocery"],[{name:"Shopping Center"},"retail"],[{name:"Urgent Care"},"medical"],[{name:"Hampton Inn"},"hotel"],[{name:"Industrial Park"},"industrial"],[{name:"Mixed-use center"},"mixed-use"],[{name:"Unnamed parcel"},"general"],
 [{name:"Unknown",business_categories:["fitness"]},"gym"],[{name:"Unknown",business_categories:["restaurants","retail"]},"general"]
 ])assert.equal(art.category(record),expected,record.name);
});
test("unknown paths safely fall back",()=>assert.equal(art.path("../../unknown"),"/artwork/general.webp"));
