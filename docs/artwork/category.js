/* Presentation-only category artwork. Never changes record classification or status. */
(function(root,factory){const api=factory();if(typeof module==="object"&&module.exports)module.exports=api;else root.NextNearbyArtwork=api;})(typeof globalThis!=="undefined"?globalThis:this,function(){
"use strict";
const categories=Object.freeze({restaurants:"restaurant",coffee:"restaurant",grocery:"grocery",retail:"retail",health:"medical",hotels:"hotel",fitness:"gym",industrial:"industrial",entertainment:"general",auto:"general",services:"general"});
const keys=new Set(["restaurant","grocery","retail","medical","hotel","single-family","townhome","apartment","park","construction","roadwork","industrial","school","mixed-use","general","gym"]);
const plannedRules=[["movie-theater","\\b(movie theaters?|cinemas?|multiplex|amc theatres?|regal cinema)\\b"],["entertainment","\\b(arcade|bowling alley|family entertainment|amusement center|trampoline park|escape room)\\b"],["gas-station","\\b(gas stations?|fuel stations?|fuel center|sheetz|quiktrip|wawa|race trac|racetrac)\\b"],["church","\\b(church|chapel|mosque|synagogue|place of worship|religious assembly|temple)\\b"],["bank","\\b(bank|credit union|financial branch)\\b"],["fast-food","\\b(fast food|drive[- ]thru|chick[- ]fil[- ]a|mcdonald'?s|wendy'?s|bojangles|popeyes|cook out)\\b"],["coffee","\\b(coffee|cafe|café|starbucks|dunkin|7 brew)\\b"],["shopping-center","\\b(shopping center|shopping plaza|retail center|shopping mall)\\b"],["auto-service","\\b(auto repair|automotive service|tire center|oil change|mechanic shop)\\b"],["car-dealership","\\b(car dealership|auto dealership|vehicle dealership)\\b"],["car-wash","\\b(car wash|carwash)\\b"],["convenience-store","\\b(convenience store|corner store)\\b"],["pharmacy","\\b(pharmacy|drugstore|walgreens|cvs pharmacy)\\b"],["dental","\\b(dental|dentist|orthodontics)\\b"],["veterinary","\\b(veterinary|animal hospital|vet clinic)\\b"],["daycare","\\b(daycare|day care|childcare|child care|preschool)\\b"],["salon","\\b(hair salon|barbershop|barber shop|beauty salon)\\b"],["self-storage","\\b(self[- ]storage|mini storage|storage facility)\\b"],["office","\\b(office building|office park|office complex)\\b"],["furniture","\\b(furniture store|furniture showroom)\\b"],["home-improvement","\\b(home improvement|home depot|lowe'?s home improvement)\\b"],["bakery","\\b(bakery|dessert shop|ice cream shop|donut shop|doughnut shop)\\b"],["pet-store","\\b(pet store|pet supply|petsmart|petco)\\b"],["garden-center","\\b(garden center|plant nursery)\\b"],["event-venue","\\b(event venue|wedding venue|banquet hall|convention center)\\b"],["condominium","\\b(condominiums?|condos?)\\b"],["senior-living","\\b(senior living|retirement community)\\b"],["subdivision","\\b(residential subdivision|housing subdivision)\\b"],["manufactured-home","\\b(manufactured home|mobile home community)\\b"],["active-adult","\\b(active adult|55\\+ community|age[- ]restricted community)\\b"],["assisted-living","\\b(assisted living|memory care|nursing home)\\b"],["build-to-rent","\\b(build[- ]to[- ]rent|single[- ]family rental community)\\b"],["custom-home","\\b(custom home development|custom homes)\\b"],["playground","\\b(playground|play area)\\b"],["greenway","\\b(greenway|multiuse trail|multi[- ]use trail)\\b"],["recreation-center","\\b(recreation center|community center|rec center)\\b"],["library","\\b(public library|library)\\b"],["fire-station","\\b(fire station|firehouse)\\b"],["government-building","\\b(town hall|city hall|government building|municipal building|courthouse)\\b"],["infrastructure","\\b(bridge replacement|utility infrastructure|infrastructure project)\\b"],["police-station","\\b(police station|police headquarters)\\b"],["ems-station","\\b(ems station|ambulance station|emergency medical services station)\\b"],["college","\\b(community college|technical college|university)\\b"],["sports-complex","\\b(sports complex|athletic complex|athletic fields?)\\b"],["aquatic-center","\\b(aquatic center|public swimming pool|natatorium)\\b"],["golf-course","\\b(golf course|golf club)\\b"],["museum","\\b(museum|science center)\\b"],["post-office","\\b(post office|postal facility)\\b"],["parking-garage","\\b(parking garage|parking deck)\\b"],["ev-charging","\\b(ev charging|electric vehicle charging|charging station)\\b"],["water-treatment","\\b(water treatment|wastewater treatment|sewage treatment)\\b"],["utility-substation","\\b(utility substation|electric substation|power substation)\\b"],["solar-farm","\\b(solar farm|solar facility|solar array)\\b"],["data-center","\\b(data center|datacenter)\\b"],["distribution-center","\\b(distribution center|fulfillment center|logistics center)\\b"],["transit-station","\\b(transit station|train station|bus terminal|rail station)\\b"],["vacant-storefront","\\b(vacant storefront|unoccupied storefront)\\b"],["demolition","\\b(demolition|building demolition)\\b"],["land-development","\\b(land development|site clearing|undeveloped acreage)\\b"],["expansion","\\b(building expansion|facility expansion|building addition)\\b"],["relocation","\\b(business relocation|store relocation)\\b"],["closure","\\b(permanent closure|permanently closed)\\b"],["renovation","\\b(renovation|building renovation|remodel)\\b"],["future-tenant","\\b(future tenant|unoccupied commercial unit|tenant unknown)\\b"]].map(([key,pattern])=>[key,new RegExp(pattern,"i")]);
const plannedKeys=new Set(plannedRules.map(([key])=>key));
function detailedCategory(r={}){const name=String(r.name||r.title||"");for(const [key,pattern] of plannedRules){if(pattern.test(name))return key;}return category(r);}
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
 const figure=doc.createElement("figure");figure.className="nn-category-art";figure.dataset.artwork=key;figure.dataset.artworkCategory=keys.has(forced)?forced:detailedCategory(record);
 const img=doc.createElement("img");img.alt="";img.width=320;img.height=180;img.loading="lazy";img.decoding="async";img.src=path(key);
 img.addEventListener("error",()=>{if(key!=="general"&&!img.dataset.fallback){img.dataset.fallback="1";img.src=path("general")}else img.hidden=true});
 const caption=doc.createElement("figcaption");caption.textContent="Illustrative image";
 figure.append(img,caption);parent.append(figure);return figure;
}
return Object.freeze({category,detailedCategory,path,mount,plannedCategories:Object.freeze([...plannedKeys])});
});
