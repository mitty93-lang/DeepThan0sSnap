"use strict";
const fs=require("node:fs"), crypto=require("node:crypto");
const {ledger}=require("./token_meter.cjs");
const decimals=10n**12n;
const q=(v)=>{if(typeof v!=="string"||!/^\d+\.\d{12}$/.test(v))throw Error("invalid exact decimal");return BigInt(v.replace(".",""));};
const show=(n)=>{let v=n<0n?-n:n;return (n<0n?"-":"")+(v/decimals).toString()+"."+(v%decimals).toString().padStart(12,"0");};
function keyed(l) {return new Map(l.events.map(e=>[e.id,e]));}
function compare(book,before,after){
 if(!Array.isArray(before)||!Array.isArray(after)||!before.length||before.length>20000||before.length!==after.length)throw Error("arrays must contain the same count, 1–20,000");
 const b=ledger(book,before), a=ledger(book,after);
 if(b.currency!==a.currency)throw Error("currencies differ");
 const ids=new Map(after.map(e=>[e.id,e]));
 const pairs=before.map(prior=>{
   const next=ids.get(prior.id);
   if(!next||["provider","model","model_version","route","prompt_tokens"].some(k=>prior[k]!==next[k]))throw Error("requests must align exactly by ID, route, model version and prompt token count");
   return [prior,next];
 });
 const cache=ledger(book,pairs.map(([p,n])=>({...p,cache_hit_tokens:n.cache_hit_tokens,cache_miss_tokens:n.cache_miss_tokens})));
 const output=ledger(book,pairs.map(([p,n])=>({...n,timestamp:p.timestamp})));
 const costs=[b,cache,output,a].map(r=>q(r.exact_total));
 const map=[b,cache,output,a].map(keyed);
 const detail=pairs.map(([p,n])=>{
   const ord=map.map(m=>m.get(p.id));
   const tt=ord.map(r=>r.exact_costs.map(q).reduce((v,u)=>v+u,0n));
   return {id:p.id,before_band:ord[0].time_band,after_band:ord[3].time_band,before_rate:ord[0].rate_id,after_rate:ord[3].rate_id,cache_effect:show(tt[1]-tt[0]),output_effect:show(tt[2]-tt[1]),time_or_rate_effect:show(tt[3]-tt[2]),total_change:show(tt[3]-tt[0])};
 });
 return {schema:"deepthan0ssnap.cachecost.v1",currency:b.currency,matched:detail.length,before:show(costs[0]),after:show(costs[3]),cache_effect:show(costs[1]-costs[0]),output_effect:show(costs[2]-costs[1]),time_or_rate_effect:show(costs[3]-costs[2]),total_change:show(costs[3]-costs[0]),detail};
}
function read(p,limit) {
 const stat=fs.lstatSync(p);
 if(!stat.isFile()||stat.size>limit)throw Error("expected a bounded regular input file");
 const b=fs.readFileSync(p);
 if(b.length>limit)throw Error("input changed while opening");
 return {source:JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(b)), sha256:crypto.createHash("sha256").update(b).digest("hex")};
}
module.exports={compare};
if(require.main===module){
 try{
   if(process.argv.length!==5)throw Error("usage: node cachecost.cjs tariffs.json before.json after.json");
   const [x,b,a]=process.argv.slice(2).map(f=>read(f,8*1024*1024));
   console.log(JSON.stringify({...compare(x.source,b.source,a.source),input_sha256:{tariffs:x.sha256,before:b.sha256,after:a.sha256}},null,2));
 }catch(e){console.error(e.message);process.exitCode=2;}
}
