import {readFileSync,writeFileSync,readdirSync} from 'node:fs';
import {join} from 'node:path';
// NN-UI-01: install shared appearance after page generation; report unconverted pages.
{
 const report={shared:[],converted:[],legacy:[]};
 const legacyRoutes=new Set(['docs/privacy/index.html','docs/source-health/index.html','docs/advertise/index.html']);
 const assets='<link rel="stylesheet" href="/nn-theme.css"><script src="/nn-appearance.js"></script><script src="/nn-navigation.js" defer></script>';
 function unify(dir){
  for(const entry of readdirSync(dir,{withFileTypes:true})){
   const file=join(dir,entry.name);
   if(entry.isDirectory()){unify(file);continue}
   if(!file.endsWith('.html'))continue;
   let html=readFileSync(file,'utf8');
   const shared=/href=["'][^"']*premium(?:-town)?\.css(?:\?[^"']*)?["']/i.test(html);
   if(shared&&/<\/head>/i.test(html)){if(!html.includes('nn-appearance.js'))html=html.replace(/<\/head>/i,assets+'</head>');report.shared.push(file);}
   else if(legacyRoutes.has(file)){
    if(!html.includes('nn-appearance.js')){
     if(/<\/head>/i.test(html))html=html.replace(/<\/head>/i,assets+'</head>');
     else html=html.replace(/<\/style>/i,'</style>'+assets+'</head><body class="nn-legacy-theme">');
     if(!html.includes('class="nn-legacy-theme"'))html=html.replace(/<body\b[^>]*>/i,'<body class="nn-legacy-theme">');
    }
    report.converted.push(file);
   }else{
    report.legacy.push(file);
    if(file!=='docs/traffic-check.html'&&!html.includes('nn-language.js')&&html.includes('</head>')){
     writeFileSync(file,html.replace('</head>','<script defer src="/nn-language.js"></script></head>'));
    }
    continue;
   }
   // Generated public business pages do not load premium.js or premium-town.js.
   if(/^docs\/(?:business-discovery|opening-calendar|businesses|radar|centers|progress|community-digest|project|local-events|replacements|developments|projects|project-index|market|local|regional-projects|transportation|commercial-properties|real-estate)\//.test(file)&&!html.includes('src="/traffic.js"')){
    html=html.replace(/<\/head>/i,'<script defer src="/traffic.js" referrerpolicy="no-referrer"></script></head>');
   }
   if(!html.includes('nn-trust-footer')){
    html=html.replace(/<nav class="nn-privacy-links"[^>]*>[\s\S]*?<\/nav>/i,'');
    const footer="<nav class=\"nn-privacy-links nn-trust-footer\" aria-label=\"Website information\"><div><strong>Company</strong><a href=\"/about/\">About Us</a><a href=\"/contact/\">Contact Us</a><a href=\"/faq/\">FAQ</a><a href=\"/advertise/\">Advertise With Us</a></div><div><strong>Resources</strong><a href=\"/real-estate/\">Real Estate Intelligence</a><a href=\"/data-sources/\">Data Sources</a><a href=\"/editorial-standards/\">Editorial Standards</a><a href=\"/report-update/\">Submit a Development</a><a href=\"/report-update/\">Report a Correction</a></div><div><strong>Legal &amp; privacy</strong><a href=\"/privacy/\">Privacy Policy</a><a href=\"/privacy/#preferences\">Cookie Preferences</a><a href=\"/terms/\">Terms of Use</a><a href=\"/disclaimer/\">Disclaimer</a><a href=\"/accessibility/\">Accessibility</a></div></nav>";
    if(/<\/footer>/i.test(html))html=html.replace(/<\/footer>/i,footer+'</footer>');
    else if(/<\/body>/i.test(html))html=html.replace(/<\/body>/i,footer+'</body>');
   }
   if(!html.includes('nn-language.js')){
    const language='<script defer src="/nn-language.js"></script>';
    html=html.replace(/<script\b|<\/head>/i,tag=>language+tag);
   }
   if(!html.includes('nn-polish.js'))html=html.replace(/<\/head>/i,'<script defer src="/nn-polish.js"></script></head>');
   // Correct a known brand typo in visible generated pages without modifying source evidence.
   html=html.replaceAll('Stuarbucks','Starbucks');
   // Format source-check dates only; preserve machine-readable dates and statuses.
   html=html.replace(/(Source checked )(\d{4}-\d\d-\d\d)(?=[<\s]|$)/g,(match,label,day)=>{
    const date=new Date(day+'T12:00:00Z');
    if(!Number.isFinite(date.getTime())||date.toISOString().slice(0,10)!==day)return match;
    return label+date.toLocaleDateString('en-US',{month:'short',day:'numeric',year:'numeric',timeZone:'UTC'});
   });
   writeFileSync(file,html);
  }
 }
 unify('docs');
 for(const file of ['docs/search/projects.json','docs/search/tracking.json','docs/map/projects.json']){
  const raw=readFileSync(file,'utf8');
  const records=JSON.parse(raw);
  function correct(value){
   if(Array.isArray(value)){value.forEach(correct);return;}
   if(!value||typeof value!=='object')return;
   for(const [key,item] of Object.entries(value)){
    if(['name','title','description','label'].includes(key)&&typeof item==='string')value[key]=item.replaceAll('Stuarbucks','Starbucks');
    else if(item&&typeof item==='object')correct(item);
   }
  }
  correct(records);
  if(JSON.stringify(records)!==JSON.stringify(JSON.parse(raw)))writeFileSync(file,JSON.stringify(records));
 }
 writeFileSync('docs/design-health.json',JSON.stringify({sharedCount:report.shared.length,convertedCount:report.converted.length,legacyCount:report.legacy.length,legacy:report.legacy}));
 console.log('Unified appearance: '+report.shared.length+' shared-theme pages; '+report.converted.length+' converted; '+report.legacy.length+' remaining');
}
