"use strict";
const assert=require("node:assert/strict"),test=require("node:test"),fs=require("node:fs"),cp=require("node:child_process");
const {compare}=require("./cachecost.cjs");
const x=()=>["sample-tariffs.json","before.json","after.json"].map(f=>JSON.parse(fs.readFileSync(f)));
test("exact independent example",()=>{
 const r=compare(...x());
 assert.deepEqual([r.before,r.after,r.cache_effect,r.output_effect,r.time_or_rate_effect,r.total_change],["0.065000000000","0.072500000000","-0.013250000000","0.004000000000","0.016750000000","0.007500000000"]);
});
test("same-run is zero",()=>{let [t,b]=x();assert.equal(compare(t,b,b).total_change,"0.000000000000");});
test("reordered pairs qualify",()=>{let [t,b,a]=x();assert.equal(compare(t,b,a.reverse()).total_change,"0.007500000000");});
test("mismatched model or case rejected",()=>{let [t,b,a]=x();a[0].id="different";assert.throws(()=>compare(t,b,a),/align/);a[0].id=b[0].id;a[0].prompt_tokens+=100;a[0].cache_hit_tokens+=100;assert.throws(()=>compare(t,b,a),/align/);});
test("negative effect for better cache, fixed output and band",()=>{
 let [t,b,a]=x();a[1].timestamp=b[1].timestamp;a[1].output_tokens=b[1].output_tokens;
 const r=compare(t,b,a);assert.equal(r.total_change,r.cache_effect);assert.equal(r.time_or_rate_effect,"0.000000000000");
});
test("real CLI",()=>{const p=cp.execFileSync(process.execPath,["cachecost.cjs","sample-tariffs.json","before.json","after.json"],{encoding:"utf8"});const y=JSON.parse(p);assert.equal(y.matched,3);assert.match(y.input_sha256.before,/^[a-f0-9]{64}$/);});
