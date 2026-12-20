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
   }else{report.legacy.push(file);continue}
   if(!html.includes('class="nn-privacy-links"')){
    const footer='<nav class="nn-privacy-links" aria-label="Privacy links"><a href="/privacy/">Privacy Policy</a><a href="/privacy/#preferences">Cookie Preferences</a></nav>';
    if(/<\/footer>/i.test(html))html=html.replace(/<\/footer>/i,footer+'</footer>');
    else if(/<\/body>/i.test(html))html=html.replace(/<\/body>/i,footer+'</body>');
   }
   writeFileSync(file,html);
  }
 }
 unify('docs');
 writeFileSync('docs/design-health.json',JSON.stringify({sharedCount:report.shared.length,convertedCount:report.converted.length,legacyCount:report.legacy.length,legacy:report.legacy}));
 console.log('Unified appearance: '+report.shared.length+' shared-theme pages; '+report.converted.length+' converted; '+report.legacy.length+' remaining');
}
