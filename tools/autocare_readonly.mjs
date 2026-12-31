import {hosting} from '../hosting-config.mjs';
// Read-only fallback when the authenticated worker cannot run. No database or provider secrets.
import {appendFileSync} from 'node:fs';
import {loadDataHealth,healthInputs} from '../traffic/data-health.mjs';
import {retry,sourceFindings,coverage,cadence} from '../traffic/autocare.mjs';
import {sitemapPaths} from '../traffic/seo-monitor.mjs';
const base=hosting().reportOrigin;
const get=(url,config={})=>retry(()=>fetch(url,{...config,redirect:'error',signal:AbortSignal.timeout(12000)}));
const report=await loadDataHealth(get),raw=healthInputs(report);
const [audit,map]=await Promise.all([get(base+'/seo-health.json'),get(base+'/sitemap.xml')]);
if(!audit.ok||!map.ok)throw Error('Live SEO reports unavailable');
const seo=await audit.json(),xml=await map.text(),paths=sitemapPaths(xml,base);
if(!raw.source.sources.length||!paths.length||!raw.projects.length)throw Error('Incomplete reports');
const groups=sourceFindings(report,raw.source),gaps=coverage(paths,raw);
const {date}=cadence(Date.now());
const time=new Intl.DateTimeFormat('en-US',{timeZone:'America/New_York',hour:'2-digit',hourCycle:'h23'}).format(new Date());
const summary=[
 '# NextNearby AutoCare · '+date+' · '+(time==='07'?'7 AM Eastern summary':'Hourly check'),
 'Read-only fallback. The owner worker did not confirm this run. No repairs or Google requests were made.',
 'Source rows checked: '+raw.source.sources.length+' · attention: '+report.sourceQueue.length+' · grouped incidents: '+groups.length,
 'Unconnected: '+report.counts.not_connected+' · county context only: '+report.summary.countyBacked+' · no backup: '+report.summary.withoutAlternative,
 'Conflicting timelines: '+report.summary.dateConflicts+' · overdue business reviews: '+report.summary.reviewDue,
 'Sitemap: '+paths.length+' · matching canonicals: '+seo.canonicalCount+' · missing coverage checks: '+gaps.length,
 'Public site checked: '+base,
 'Last published source report: '+raw.source.generated+(report.freshness.sourceReportStale?' (stale or unavailable)':''),
 'Town report: '+(report.freshness.townReportStale?'stale or unavailable':'within freshness window')
].join('\n\n');
console.log(summary);
if(process.env.GITHUB_STEP_SUMMARY)appendFileSync(process.env.GITHUB_STEP_SUMMARY,summary+'\n');
if(seo.host!==base||report.freshness.sourceReportStale||report.freshness.townReportStale||gaps.length||paths.length!==seo.total||paths.length!==(xml.match(/<loc>/g)||[]).length||seo.canonicalCount!==seo.total||seo.issues?.length||seo.bilingual?.issueCount)throw Error('Published data needs investigation');
