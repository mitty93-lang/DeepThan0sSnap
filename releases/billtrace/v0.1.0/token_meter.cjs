'use strict';
// DeepThan0sSnap | Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
const KEY=/^[A-Za-z0-9][A-Za-z0-9._:/-]{0,119}$/;
const CUR=/^[A-Z]{3}$/;
const SCALE=1000000n;
function requireInput(ok,message){if(!ok)throw Error(message);}
function shape(o,key){requireInput(o&&typeof o==='object'&&!Array.isArray(o)&&Object.keys(o).sort().join(' ')===key.split(' ').sort().join(' '),'Unexpected or missing fields: '+key);return o;}
function token(x){requireInput(typeof x==='string'&&KEY.test(x),'Invalid identifier');return x;}
function utc(x){
  requireInput(typeof x==='string'&&/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{3})?Z$/.test(x),'Use ISO-8601 UTC timestamps ending in Z');
  const stamp=Date.parse(x), canon=x.length===20?x.replace('Z','.000Z'):x;
  requireInput(Number.isFinite(stamp)&&new Date(stamp).toISOString()===canon,'Invalid calendar timestamp');
  return stamp;
}
function date(x){requireInput(typeof x==='string'&&/^\d{4}-\d\d-\d\d$/.test(x),'Invalid holiday date');utc(x+'T00:00:00Z');return x;}
function source(x){let u;try{u=new URL(x);}catch{}requireInput(typeof x==='string'&&x.length<=512&&u&&u.protocol==='https:'&&!u.username&&!u.password,'Source must be an HTTPS URL without embedded credentials');return x;}
function rate(x){requireInput(typeof x==='string'&&/^\d{1,9}(?:\.\d{1,6})?$/.test(x),'Rates must be decimal strings with up to six decimal places');const [a,b='']=x.split('.');return BigInt(a)*SCALE+BigInt(b.padEnd(6,'0'));}
function count(x){requireInput(Number.isSafeInteger(x)&&x>=0,'Token counts must be nonnegative safe integers');return BigInt(x);}
function minute(x,end=false){requireInput(typeof x==='string'&&(/^(?:[01]\d|2[0-3]):[0-5]\d$/.test(x)||(end&&x==='24:00')),'Invalid wall-clock boundary');return Number(x.slice(0,2))*60+Number(x.slice(3));}
function fmt(n,p){const b=10n**BigInt(p);return String(n/b)+'.'+String(n%b).padStart(p,'0');}
function route(x){return [x.provider,x.model,x.model_version,x.route].map(token).join('|');}
function group(rows,limit){requireInput(Array.isArray(rows)&&rows.length<=limit,'Unexpected array length');return rows;}
const days=['Sun','Mon','Tue','Wed','Thu','Fri','Sat'];
function asCalendar(t,zone){
  let f;
  try{f=new Intl.DateTimeFormat('en-US',{timeZone:zone,year:'numeric',month:'2-digit',day:'2-digit',weekday:'short',hour:'2-digit',minute:'2-digit',hourCycle:'h23'});}
  catch{throw Error('Invalid IANA timezone');}
  return t=>{const q=Object.fromEntries(f.formatToParts(new Date(t)).map(({type,value})=>[type,value]));return {day:days.indexOf(q.weekday),date:q.year.padStart(4,'0')+'-'+q.month+'-'+q.day,minute:Number(q.hour)*60+Number(q.minute)};};
}
function tariff(book){
  shape(book,'version tariffs');requireInput(book.version===1,'Unsupported tariff book version');
  const map=new Map(),revIds=new Set();
  for(const x of group(book.tariffs,5000)){
    shape(x,'id provider model model_version route valid_from valid_until currency timezone source calendar_source promotion holidays peak peak_rates off_peak_rates');
    const key=route(x),id=token(x.id),from=utc(x.valid_from),until=x.valid_until===null?Infinity:utc(x.valid_until);
    requireInput(!revIds.has(id)&&from<until&&typeof x.currency==='string'&&CUR.test(x.currency),'Duplicate revision, invalid range or currency');
    revIds.add(id);source(x.source);source(x.calendar_source);token(x.promotion);
    const windows=Array.from({length:7},()=>[]);
    for(const w of group(x.peak,200)){
      shape(w,'days start end');
      const a=minute(w.start),b=minute(w.end,true),ds=group(w.days,7);
      requireInput(a<b&&ds.length>0&&new Set(ds).size===ds.length,'Empty or repeated time window');
      for(const d of ds){requireInput(Number.isInteger(d)&&d>=0&&d<=6,'Invalid weekday (0–6)');windows[d].push([a,b]);}
    }
    for(const ws of windows){ws.sort((a,b)=>a[0]-b[0]);requireInput(ws.every((w,i)=>!i||ws[i-1][1]<=w[0]),'Overlapping peak windows');}
    const h=group(x.holidays,3700).map(date);requireInput(h.length===new Set(h).size,'Duplicate holiday');
    const prices=r=>{shape(r,'cache_hit cache_miss output');return [r.cache_hit,r.cache_miss,r.output].map(rate);};
    const t={x,from,until,windows,holidays:new Set(h),toLocal:asCalendar(from,x.timezone),peak:prices(x.peak_rates),off:prices(x.off_peak_rates)};
    if(!map.has(key))map.set(key,[]);map.get(key).push(t);
  }
  for(const ts of map.values()){ts.sort((a,b)=>a.from-b.from);requireInput(ts.every((r,i)=>!i||ts[i-1].until<=r.from),'Overlapping tariff revisions');}
  return map;
}
function lookup(ts,t){
  let lo=0,hi=ts.length;
  while(lo<hi){const mid=lo+((hi-lo)>>1);if(ts[mid].from<=t)lo=mid+1;else hi=mid;}
  requireInput(lo&&t<ts[lo-1].until,'No applicable rate revision');return ts[lo-1];
}
function ledger(book,events){
  const map=tariff(book),seen=new Set(),rows=[],totals=[0n,0n,0n];let currency=null;
  for(const e of group(events,100000)){
    shape(e,'id timestamp provider model model_version route prompt_tokens cache_hit_tokens cache_miss_tokens output_tokens');
    const id=token(e.id),t=utc(e.timestamp);
    requireInput(!seen.has(id),'Duplicate event ID');seen.add(id);
    const counts=[e.cache_hit_tokens,e.cache_miss_tokens,e.output_tokens].map(count);
    requireInput(count(e.prompt_tokens)===counts[0]+counts[1],'Prompt total must equal cache hit + miss');
    const r=lookup(map.get(route(e))??[],t),x=r.x,l=r.toLocal(t);
    const peak=!r.holidays.has(l.date)&&r.windows[l.day].some(([a,b])=>a<=l.minute&&l.minute<b);
    requireInput(currency===null||currency===x.currency,'Cannot aggregate mixed currencies');currency=x.currency;
    const parts=counts.map((n,i)=>n*(peak?r.peak:r.off)[i]);
    for(let i=0;i<3;i++)totals[i]+=parts[i];
    rows.push({id, timestamp:e.timestamp, provider:e.provider, model:e.model, model_version:e.model_version, route:e.route, rate_id:x.id, currency, local_date:l.date, time_band:peak?'peak':'off_peak', timezone:x.timezone, source:x.source, calendar_source:x.calendar_source, promotion:x.promotion, valid_from:x.valid_from, valid_until:x.valid_until, token_counts:counts.map(String), exact_costs:parts.map(n=>fmt(n,12))});
  }
  const total=totals.reduce((a,b)=>a+b,0n);
  return {schema:'deepthan0ssnap.token-meter.v1',components:['cache_hit','cache_miss','output'],currency,events:rows,component_totals:totals.map(n=>fmt(n,12)),exact_total:fmt(total,12),rounded_total:fmt((total+500000n)/SCALE,6)};
}
module.exports={ledger};
if(require.main===module){
  const fs=require('node:fs'), crypto=require('node:crypto');
  function open(path,max){
    const fd=fs.openSync(path,'r');
    try{const s=fs.fstatSync(fd);requireInput(s.isFile()&&s.size<=max,'File must be regular and within limit');const b=Buffer.alloc(s.size+1),n=fs.readSync(fd,b,0,b.length,0);requireInput(n===s.size,'Input changed while reading');const used=b.subarray(0,n);return {data:JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(used)),sha:crypto.createHash('sha256').update(used).digest('hex')};}finally{fs.closeSync(fd);}
  }
  try{
    requireInput(process.argv.length===4,'Usage: node token_meter.cjs tariffs.json events.json');
    const b=open(process.argv[2],8388608),e=open(process.argv[3],33554432);
    process.stdout.write(JSON.stringify({...ledger(b.data,e.data),tariffs_sha256:b.sha,events_sha256:e.sha},null,2)+'\n');
  }catch(e){console.error('TokenMeter: '+e.message);process.exitCode=2;}
}
