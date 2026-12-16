'use strict';
const {spawnSync}=require('node:child_process'),fs=require('node:fs'),path=require('node:path'),os=require('node:os'),assert=require('node:assert/strict');
const d=fs.mkdtempSync(path.join(os.tmpdir(),'billtrace-'));
function cli(p){return spawnSync(process.execPath,['billtrace.cjs','tariffs.json','events.json',p],{encoding:'utf8'});}
function change(name,change){const i=JSON.parse(fs.readFileSync('invoice.json'));change(i);const p=path.join(d,name);fs.writeFileSync(p,JSON.stringify(i));return cli(p);}
try {
 const p=cli('invoice.json');assert.equal(p.status,0,p.stderr);const r=JSON.parse(p.stdout);
 assert.deepEqual(r.lines.map(x=>x.computed),['0.01','0.00']);
 const meter=JSON.parse(fs.readFileSync('computed-ledger.json'));
 // Independent arithmetic at the official example rates: 20k hit, 10k miss, 1k output.
 assert.deepEqual(meter.events.map(e=>e.time_band),['peak','off_peak','peak']);
 assert.deepEqual(meter.events.map(e=>e.exact_costs),[
  ['0.000120000000','0.003000000000','0.001200000000'],
  ['0.000060000000','0.001500000000','0.000600000000'],
  ['0.000120000000','0.003000000000','0.001200000000']]);
 const missing=change('missing',i=>i.lines.pop());assert.equal(missing.status,1);assert.deepEqual(JSON.parse(missing.stdout).missing_events,['evt-2']);
 const discrepancy=change('discrepancy',i=>{i.lines[0].billed_usd='0.02';});assert.equal(discrepancy.status,1);assert.equal(JSON.parse(discrepancy.stdout).lines[0].difference,'0.01');
 for(const [name,f] of [['duplicate',i=>i.lines[1].event_ids.push('evt-1')],['unknown',i=>i.lines[1].event_ids.push('unknown')],['rounding',i=>i.rounding='per-event'],['currency',i=>i.currency='EUR']]){
  const p=change(name,f);assert.equal(p.status,2);assert.equal(p.stdout,'');
 }
 console.log(JSON.stringify({matched:r,missing_event_detected:true,one_cent_difference:true,rejected_contracts:4},null,2));
} finally {fs.rmSync(d,{recursive:true,force:true});}
