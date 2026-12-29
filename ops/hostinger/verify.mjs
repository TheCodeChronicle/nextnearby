// Run from any directory using Node 22+. No GitHub or Render required.
import {spawnSync} from 'node:child_process';
import {readdirSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {join} from 'node:path';
const root=fileURLToPath(new URL('../../',import.meta.url));
const env={...process.env};
for(const k of Object.keys(env))if(k.startsWith('NN_')||k==='REPORT_KEY'||k==='STRIPE_TEST_SECRET'||k==='RENDER'||k==='RENDER_EXTERNAL_HOSTNAME')delete env[k];
function run(args){const r=spawnSync(process.execPath,args,{cwd:root,env,stdio:'inherit'});if(r.error)throw r.error;if(r.status!==0)process.exit(r.status||1)}
for(const file of ['hosting-config.mjs','build-static.mjs','traffic/server.mjs'])run(['--check',file]);
const tests=readdirSync(join(root,'traffic')).filter(f=>f.endsWith('.test.mjs')).sort().map(f=>'traffic/'+f);
if(!tests.includes('traffic/hosting-config.test.mjs'))throw Error('Migration tests missing');
run(['--test',...tests]);
console.log('Isolated module tests passed. Browser, build and live checks remain separate.');
