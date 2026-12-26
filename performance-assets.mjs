import {readFileSync,writeFileSync,existsSync} from 'node:fs';
import {gzipSync,brotliCompressSync,constants} from 'node:zlib';
export const inventory=['docs/index.html','docs/search/projects.json','docs/map/projects.json','docs/transportation-data.json','docs/business-verification/registry.json','docs/search/milestones.json','docs/updates/history.json','docs/updates/events.json','docs/updates/opening-cards.json','docs/community-feed.js','docs/home-updates.js','docs/premium.css','docs/premium-explore.css','docs/search/search.js','docs/map/map.js'];
export function compactJson(raw){return JSON.stringify(JSON.parse(raw));}
export function sizes(raw){return {bytes:Buffer.byteLength(raw),gzipBytes:gzipSync(raw,{level:6}).length,brotliBytes:brotliCompressSync(raw,{params:{[constants.BROTLI_PARAM_QUALITY]:4}}).length};}
export function performanceReport(files=inventory,root=''){
 const assets=[];
 for(const path of files){const file=root+path;if(!existsSync(file))continue;const before=readFileSync(file);let after=before;if(path.endsWith('.json')){after=Buffer.from(compactJson(before.toString('utf8')));if(after.length<before.length)writeFileSync(file,after);else after=before;}
 assets.push({path:path.replace(/^docs\//,''),originalBytes:before.length,...sizes(after),savedBytes:before.length-after.length});}
 return {generated:new Date().toISOString(),scope:'Static asset sizes; gzip and Brotli are estimates, not measured network transfers or Core Web Vitals.',assets:assets.sort((a,b)=>b.bytes-a.bytes)};
}
