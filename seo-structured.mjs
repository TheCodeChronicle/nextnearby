// Explicit route semantics. Records describe reported development, not actual operating businesses.
export function recordSchemaType(route){
 if(/^businesses\/(?!locations\/|coming-soon$|recently-opened$|reported-open$|proposed$|announced$)[a-z0-9-]+$/.test(route))return 'WebPage';
 if(/^project\/[a-f0-9]{32}$/.test(route)||/^developments\/[a-z0-9-]+$/.test(route))return 'WebPage';
 return null;
}
export function recordAbout(name,town){
 if(typeof name!=='string'||!name.trim()||typeof town!=='string'||!town.trim())return {};
 return {about:{'@type':'Thing',name:name.trim()},spatialCoverage:{'@type':'Place',name:town.trim()+', North Carolina'}};
}
export function generatedGraph({base,url,route,title,description,crumbs,collection=false,record}){
 const schema={'@type':'BreadcrumbList','@id':url+'#breadcrumbs',itemListElement:crumbs.map(([name,item],i)=>({'@type':'ListItem',position:i+1,name,item}))};
 const type=record?'WebPage':recordSchemaType(route)|| (collection?'CollectionPage':'WebPage');
 return {'@context':'https://schema.org','@graph':[
  {'@type':'WebSite','@id':base+'/#website',url:base+'/',name:'NextNearby'},
  schema,
  {'@type':type,'@id':url+'#page',url,name:title,description,inLanguage:'en-US',isPartOf:{'@id':base+'/#website'},breadcrumb:{'@id':url+'#breadcrumbs'},...(record?recordAbout(record.name,record.town):{})}
 ]};
}
