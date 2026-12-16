'use strict';
const fs=require('node:fs'), crypto=require('node:crypto'),{ledger}=require('./token_meter.cjs');
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const scale=1000000000000n;
const check=(p,m)=>{if(!p)throw Error(m);};
function read(p){const s=fs.statSync(p);check(s.isFile()&&s.size<=4000000,'bounded regular JSON required');const b=fs.readFileSync(p);check(b.length===s.size,'file changed');return {object:JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(b)),sha:sha(b)};}
function exact(t){check(typeof t==='string'&&/^\d+\.\d{12}$/.test(t),'invalid exact amount');return BigInt(t.replace('.',''));}
function cents(t){check(typeof t==='string'&&/^\d{1,12}\.\d{2}$/.test(t),'invalid billed amount');return BigInt(t.replace('.',''));}
function show(n){return (n<0n?'-':'')+String((n<0n?-n:n)/100n)+'.'+String((n<0n?-n:n)%100n).padStart(2,'0');}
function reconcile(rate,events,invoice){
 const l=ledger(rate,events);
 check(invoice.currency==='USD'&&invoice.currency===l.currency&&invoice.rounding==='half-up-after-line-sum'&&Array.isArray(invoice.lines)&&invoice.lines.length>0&&invoice.lines.length<=10000,'unsupported invoice contract');
 const m=new Map(l.events.map(r=>[r.id,r])),seen=new Set(),lineIds=new Set(),details=[];
 for(const line of invoice.lines){
  check(typeof line.id==='string'&&line.id.length>0&&!lineIds.has(line.id)&&Array.isArray(line.event_ids)&&line.event_ids.length>0,'invalid/duplicate line');
  lineIds.add(line.id);let value=0n;
  for(const id of line.event_ids){check(typeof id==='string'&&m.has(id)&&!seen.has(id),'unknown or double-allocated event');seen.add(id);value+=m.get(id).exact_costs.reduce((x,y)=>x+exact(y),0n);}
  const booked=cents(line.billed_usd);const computed=(value+scale/200n)/(scale/100n);
  details.push({id:line.id,events:line.event_ids.length,billed:show(booked),computed:show(computed),difference:show(booked-computed)});
 }
 const missing=[...m.keys()].filter(k=>!seen.has(k));
 return {currency:l.currency,status:missing.length||details.some(x=>x.difference!=='0.00')?'review':'matched',missing_events:missing,lines:details};
}
try{
 check(process.argv.length===5,'usage: node billtrace.cjs tariffs.json events.json invoice.json');
 const [r,e,i]=process.argv.slice(2).map(read);const out=reconcile(r.object,e.object,i.object);
 console.log(JSON.stringify({...out,inputs:[r.sha,e.sha,i.sha]},null,2));process.exitCode=out.status==='matched'?0:1;
}catch(e){console.error('BillTrace: '+e.message);process.exitCode=2;}
