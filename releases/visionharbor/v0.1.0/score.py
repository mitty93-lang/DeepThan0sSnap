"""Score a fixed palette task; disclose incomplete and wrong cases."""
import json,math,re,sys
from pathlib import Path
def grade(r):
    v=re.sub('[^a-z ]+','',r['answer'].lower()).strip()
    a=r['expected']
    return r['finish']=='stop' and v in {a,'the color is '+a,'the shape is '+a,'the large shape is '+a}
def score(rows):
    rows=sorted(rows,key=lambda r:r['elapsed_seconds'])
    passed={r['id'] for r in rows if grade(r)}
    pairs={r['id'].split('-')[0] for r in rows}
    return dict(total=len(rows),correct=len(passed),truncated=sum(r['finish']=='length' for r in rows),
       correct_swap_pairs=sum(all(f'{k}-{c}' in passed for c in ('red','blue')) for k in pairs),
       p95_runtime_seconds=rows[math.ceil(.95*len(rows))-1]['elapsed_seconds'] if rows else None,
       wrong=[r['id'] for r in rows if r['id'] not in passed])
if __name__=='__main__':
    rows=[json.loads(line) for line in Path(sys.argv[1]).read_text().splitlines() if line]
    output={'cli':score(rows)}
    if len(sys.argv)>2:
        evidence=json.loads(Path(sys.argv[2]).read_bytes())
        for w in (1220,390):output[str(w)]=score([r for r in evidence['browser_rows'] if r['width']==w])
        output['external_browser_requests']=evidence['external_browser_requests']
    print(json.dumps(output,indent=2))
