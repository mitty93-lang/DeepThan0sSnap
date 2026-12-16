import hashlib,json,subprocess,sys,re,tempfile
from pathlib import Path
d=Path(__file__).resolve().parent
plan=json.loads((d/'govinfo/plan.json').read_bytes())
def run(script,*a):return subprocess.run([sys.executable,'-B',str(d/script),*map(str,a)],capture_output=True)
with tempfile.TemporaryDirectory() as work:
 q=Path(work);bad=q/'invalid<sample>.png';bad.write_bytes(b'bad raster')
 pages=[d/'govinfo'/v['filename'] for v in plan]
 raw=run('turnpack.py',pages[0],bad,pages[1])
 assert raw.returncode==1,raw.stderr
 b=json.loads(raw.stdout);opened=[]
 assert [r['status'] for r in b['pages']]==['read','invalid','read'],b
 for expected,r,f in zip(plan,(b['pages'][0],b['pages'][2]),pages):
  assert r['source_sha256']==hashlib.sha256(f.read_bytes()).hexdigest()
  assert r['rotation']==expected['corrective']
  norm=lambda text:' '.join(re.findall('[a-z0-9]+',text.lower()))
  hit=[p for p in expected['phrases'] if p in norm(r['text'])]
  prior=[p for p in expected['phrases'] if p in norm(r['attempts'][0]['text'])]
  opened.append(dict(page=r['page'],rotation=r['rotation'],phrases=hit,baseline=prior,expected=expected['phrases']))
 j=q/'batch.json';j.write_bytes(raw.stdout);target=q/'review.html'
 rendered=run('review.py',j,target);assert rendered.returncode==0,rendered.stderr
 html=target.read_text()
 assert '1 of 3 pages need review.' in html and 'invalid&lt;sample&gt;.png' in html
 for page in pages:assert hashlib.sha256(page.read_bytes()).hexdigest() in html
 tamper=q/'bad-metadata.json';b['pages'][0]['source_sha256']='<script>invalid</script>'
 tamper.write_text(json.dumps(b));badout=q/'bad-report.html'
 assert run('review.py',tamper,badout).returncode==2 and not badout.exists()
 assert '<script' not in html and '<img' not in html
 prior=html;assert run('review.py',j,target).returncode==2 and target.read_text()==prior
 assert html.index('Page 1')<html.index('Page 2')<html.index('Page 3')
 print(json.dumps(dict(cases=opened,html_sha256=hashlib.sha256(html.encode()).hexdigest(),partial_failure=True,overwrite_rejected=True,bad_digest_rejected=True),indent=2,sort_keys=True))
