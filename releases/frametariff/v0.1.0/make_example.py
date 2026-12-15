"""Generate deterministic original tone/silence timing fixtures and a fictional tariff."""
import hashlib,json,pathlib,wave
rows=[]
for label,n,hz in [('first',2001,8000),('second',12001,16000)]:
    p=pathlib.Path(label+'.wav')
    with wave.open(str(p),'wb') as w:
        w.setparams((1,2,hz,0,'NONE','not compressed'))
        w.writeframes(b'\x00\x00'*n)
    rows.append(dict(file=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
plan=dict(currency='USD',quantum_seconds=1,minimum_quanta=1,rate_per_quantum='0.012500',clips=rows)
pathlib.Path('plan.json').write_text(json.dumps(plan,indent=2)+'\n')
