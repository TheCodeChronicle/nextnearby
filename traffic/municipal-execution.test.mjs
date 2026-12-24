import {test} from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {mkdtempSync,writeFileSync,chmodSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';

const moduleUrl=new URL('./municipal-execution.mjs',import.meta.url).href;

// Each test gets a fresh isolated module and a fake Python executable.
// No municipal API calls, production secrets or database writes are possible.
function isolated(t,scenario,source,enabled='enabled',imports='disabled'){
 const dir=mkdtempSync(join(tmpdir(),'nn-municipal-test-'));
 t.after(()=>rmSync(dir,{recursive:true,force:true}));
 const fake=join(dir,'python3');
 const fakeSource=[
  '#!'+process.execPath,
  'const args=process.argv.slice(2);',
  'if(args.includes("--help")){if(process.env.PATH.includes("missing"))process.exit(1);console.log("--record-history --write");process.exit(0)}',
  imports==='enabled'?'if(!args.includes("--write")||args.includes("--record-history"))process.exit(9);':'if(!args.includes("--record-history")||args.includes("--write"))process.exit(9);',
  scenario
 ].join('\n');
 writeFileSync(fake,fakeSource);
 chmodSync(fake,0o700);
 const r=spawnSync(process.execPath,['--input-type=module','-e',
  'import assert from "node:assert/strict"; const {executeMunicipalCheck,municipalExecutionStatus}=await import('+JSON.stringify(moduleUrl)+');'+source
 ],{env:{PATH:dir,NN_MUNICIPAL_EXECUTION:enabled,NN_MUNICIPAL_IMPORTS:imports},encoding:'utf8',timeout:10000});
 assert.equal(r.status,0,r.stderr||r.stdout||String(r.error));
}
const ok='console.log(JSON.stringify({mode:"dry-run",candidates:12,publication_allowed:false}))';

test('municipal execution disabled by default',t=>{
 isolated(t,ok,'assert.equal(municipalExecutionStatus().enabled,false);assert.deepEqual(await executeMunicipalCheck(),{status:503})','disabled');
});
test('municipal production writes blocked even when enabled',t=>{
 isolated(t,ok,'assert.equal(municipalExecutionStatus().enabled,true);assert.deepEqual(await executeMunicipalCheck({write:true}),{status:403})');
});
test('municipal dry run accepts aggregate-only successful response',t=>{
 isolated(t,ok,'const r=await executeMunicipalCheck();assert.deepEqual(r,{status:200,result:{mode:"dry-run",candidates:12,confirmed:null,publication_allowed:false}});assert.equal(municipalExecutionStatus().active,false)');
});
test('municipal concurrent execution rejected',t=>{
 isolated(t,'setTimeout(()=>{'+ok+'},250)','const first=executeMunicipalCheck();assert.equal(municipalExecutionStatus().active,true);assert.deepEqual(await executeMunicipalCheck(),{status:409});assert.equal((await first).status,200);assert.equal(municipalExecutionStatus().active,false)');
});
test('municipal invalid or publication-enabled output rejected',t=>{
 isolated(t,'console.log(JSON.stringify({mode:"dry-run",candidates:12,publication_allowed:true}))','assert.equal((await executeMunicipalCheck()).status,502);assert.equal(municipalExecutionStatus().active,false)');
});
test('municipal child process failure rejected',t=>{
 isolated(t,'process.exit(1)','assert.equal((await executeMunicipalCheck()).status,502);assert.equal(municipalExecutionStatus().active,false)');
});
test('municipal excessive output rejected',t=>{
 isolated(t,'console.log("x".repeat(20000))','assert.equal((await executeMunicipalCheck()).status,502);assert.equal(municipalExecutionStatus().active,false)');
});

test('explicitly enabled review import confirms all candidates',t=>{
 isolated(t,'console.log(JSON.stringify({mode:"write",candidates:12,confirmed:12,publication_allowed:false}))','assert.deepEqual(await executeMunicipalCheck({write:true}),{status:200,result:{mode:"write",candidates:12,confirmed:12,publication_allowed:false}})','enabled','enabled');
});
test('partial import confirmation fails closed',t=>{
 isolated(t,'console.log(JSON.stringify({mode:"write",candidates:12,confirmed:11,publication_allowed:false}))','assert.equal((await executeMunicipalCheck({write:true})).status,502)','enabled','enabled');
});
test('import switch cannot override disabled runtime execution',t=>{
 isolated(t,ok,'assert.equal((await executeMunicipalCheck({write:true})).status,403)','disabled','enabled');
});
test('publication-enabled import result rejected',t=>{
 isolated(t,'console.log(JSON.stringify({mode:"write",candidates:12,confirmed:12,publication_allowed:true}))','assert.equal((await executeMunicipalCheck({write:true})).status,502)','enabled','enabled');
});
