/* Presentation-only category artwork. Never changes record classification or status. */
(function(root,factory){const api=factory();if(typeof module==="object"&&module.exports)module.exports=api;else root.NextNearbyArtwork=api;})(typeof globalThis!=="undefined"?globalThis:this,function(){
"use strict";
const categories=Object.freeze({restaurants:"restaurant",coffee:"restaurant",grocery:"grocery",retail:"retail",health:"medical",hotels:"hotel",fitness:"gym",industrial:"industrial",entertainment:"general",auto:"general",services:"general"});
const keys=new Set(["restaurant","grocery","retail","medical","hotel","single-family","townhome","apartment","park","construction","roadwork","industrial","school","mixed-use","general","gym"]);
function category(r={}){
 const title=String(r.name||r.title||"").toLowerCase(),description=String(r.description||"").toLowerCase(),text=title+" "+description;
 const explicit=Array.isArray(r.business_categories)?r.business_categories:[];
 // Specific title evidence has priority over broad categories.
 if(/\b(town\s*homes?|townhouses?)\b/.test(title))return "townhome";
 if(/\b(apartments?|multi[- ]?family|condominiums?|condos?)\b/.test(title))return "apartment";
 if(/\b(single[- ]family|detached homes?)\b/.test(title))return "single-family";
 if(/\b(mixed[- ]use)\b/.test(title))return "mixed-use";
 if(/\b(gym|fitness|planet fitness|anytime fitness|ymca|pilates|orangetheory|crossfit)\b/.test(title))return "gym";
 if(/\b(greenway|playground|public park|community park|recreation center|sports complex|athletic fields?|trailhead)\b/.test(title)||/\bpark$/.test(title)&&!/\b(industrial|business|office|mobile home|manufactured home|shopping)\b/.test(title))return "park";
 if(/\b(school|academy|campus|education center)\b/.test(title)&&!/\b(school road|school rd)\b/.test(title))return "school";
 if(/\b(road widening|roadway|roadwork|interchange|bypass|bridge|intersection|highway improvements?|street improvements?|roundabout)\b/.test(title))return "roadwork";
 const distinct=[...new Set(explicit.map(c=>categories[String(c).toLowerCase()]).filter(Boolean))];
 if(distinct.length===1&&distinct[0]!=="general")return distinct[0];
 if(/\b(grocery|supermarket|publix|aldi|lidl|wegmans|food lion|harris teeter|trader joe'?s|whole foods)\b/.test(title))return "grocery";
 if(/\b(restaurant|coffee|cafe|café|pizza|dining|burger|taco|chick[- ]fil[- ]a|biscuitville|dunkin|starbucks|mcdonald'?s|7 brew|cook out|chipotle|wendy'?s|popeyes|bojangles|zaxby'?s|sonic|subway|panera)\b/.test(title))return "restaurant";
 if(/\b(medical|hospital|clinic|urgent care|dental|dentist|healthcare|health center|pharmacy|orthodontics)\b/.test(title))return "medical";
 if(/\b(hotel|motel|hampton inn|holiday inn|marriott|hyatt|hilton|comfort inn|fairfield inn)\b/.test(title))return "hotel";
 if(/\b(warehouse|industrial|distribution center|manufacturing|logistics)\b/.test(title))return "industrial";
 if(/\b(retail|shopping center|shopping plaza|outlet|department store|target|walmart|lowe'?s|home depot|dollar general|dollar tree)\b/.test(title))return "retail";
 if(r.group==="homes"){
   if(/\b(town\s*homes?|townhouses?)\b/.test(text)&&!/\b(single[- ]family|apartments?|multi[- ]?family)\b/.test(text))return "townhome";
   if(/\b(apartments?|multi[- ]?family|condominiums?)\b/.test(text)&&!/\b(single[- ]family|town\s*homes?)\b/.test(text))return "apartment";
   if(/\b(single[- ]family|detached homes?)\b/.test(text)&&!/\b(town\s*homes?|apartments?|multi[- ]?family)\b/.test(text))return "single-family";
   return "construction"; // Do not guess housing type from a subdivision name.
 }
 if(/\b(fire station|library|municipal|government building|community center)\b/.test(title))return "general";
 if(r.stage==="under construction")return "construction";
 return "general";
}
function path(key){return "/artwork/"+(keys.has(key)?key:"general")+".webp";}
function mount(parent,record,forced){
 const key=keys.has(forced)?forced:category(record);const doc=parent.ownerDocument;
 const figure=doc.createElement("figure");figure.className="nn-category-art";figure.dataset.artwork=key;
 const img=doc.createElement("img");img.alt="";img.width=320;img.height=180;img.loading="lazy";img.decoding="async";img.src=path(key);
 img.addEventListener("error",()=>{if(key!=="general"&&!img.dataset.fallback){img.dataset.fallback="1";img.src=path("general")}else img.hidden=true});
 const caption=doc.createElement("figcaption");caption.textContent="Illustrative image";
 figure.append(img,caption);parent.append(figure);return figure;
}
return Object.freeze({category,path,mount});
});
