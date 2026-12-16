"""Accept TurnRead batch JSON and create a passive, self-contained review page."""
import argparse,html,json,re,sys
from pathlib import Path
def render(doc):
 rows=doc['pages'];out=[]
 if not isinstance(rows,list) or not 1<=len(rows)<=16:raise ValueError('invalid review page count')
 for i,r in enumerate(rows,1):
  status=r['status']
  if r['page']!=i or status not in {'read','review','invalid'} or not isinstance(r['file'],str):raise ValueError('invalid ordinal or status')
  esc=html.escape
  t=r.get('text'); rotation=r.get('rotation')
  if status=='read' and (not isinstance(t,str) or not t or rotation not in (0,90,180,270)):raise ValueError('read page lacks text or orientation')
  if status!='read' and t is not None:raise ValueError('unverified text cannot be reported as read')
  digest=r.get('source_sha256')
  if status!='invalid' and (not isinstance(digest,str) or not re.fullmatch('[0-9a-f]{64}',digest)):raise ValueError('page lacks a valid declared source digest')
  provenance=f'<p>Source SHA-256: <code>{digest}</code></p>' if status!='invalid' else '<p>Source digest unavailable for invalid raster.</p>'
  title=f'Page {i} · {esc(r["file"])}'
  if status=='read':
   body=f'<p>Corrective rotation: {rotation}°</p><pre>{esc(t)}</pre>'
  else:body='<p>Needs manual review; automatic text withheld.</p>'
  out.append(f'<section><h2>{title}</h2><p>Status: {status}</p>{provenance}{body}</section>')
 count=sum(r['status']!='read' for r in rows)
 return '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>TurnRead review</title><main><h1>OCR review</h1><p>'+str(count)+' of '+str(len(rows))+' pages need review.</p>'+''.join(out)+'</main></html>\n'
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('batch',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
 with a.batch.open('rb') as f:b=f.read(2_000_001)
 if len(b)>2_000_000:raise ValueError('batch file too large')
 result=render(json.loads(b))
 with a.output.open('x',encoding='utf-8',newline='\n') as f:f.write(result)
if __name__=='__main__':
 try:main()
 except (OSError,ValueError,KeyError,TypeError,RecursionError) as e:print(f'TurnRead review: {e}',file=sys.stderr);raise SystemExit(2)
