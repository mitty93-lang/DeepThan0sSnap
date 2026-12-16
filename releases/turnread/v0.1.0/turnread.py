"""Read a local sideways or upside-down scan without changing the original."""
import argparse,csv,hashlib,io,json,re,subprocess,sys,tempfile
from pathlib import Path
from PIL import Image
def read(p):
 if p.stat().st_size>8_000_000:raise ValueError('file size limit')
 b=p.read_bytes()
 with Image.open(io.BytesIO(b),formats=['PNG','JPEG']) as i:
  if getattr(i,'n_frames',1)!=1 or i.width*i.height>10_000_000:raise ValueError('single bounded page required')
  return b,i.convert('L')
def attempt(im,rotation,folder):
 rotated=im.rotate(rotation,expand=True,fillcolor=255);rotated.save(folder/'page.png')
 r=subprocess.run(['tesseract',str(folder/'page.png'),'stdout','-l','eng','--psm','6','tsv'],capture_output=True,timeout=15)
 if r.returncode:raise ValueError('local Tesseract failed')
 items=[]
 for x in csv.DictReader(io.StringIO(r.stdout.decode()),delimiter='\t'):
  if x.get('level')=='5' and x.get('text','').strip():
   conf=float(x['conf']);text=x['text'].strip()
   if conf>=0:items.append((text,conf))
 score=sum(max(0,conf-35)*len(re.sub('[^A-Za-z]','',t)) for t,conf in items)
 return dict(rotation=rotation,score=round(score,6),text=' '.join(t for t,c in items),words=len(items))
def recognize(p):
 raw,im=read(p)
 with tempfile.TemporaryDirectory() as work:
  picks=[attempt(im,r,Path(work)) for r in (0,90,180,270)]
 ranked=sorted(picks,key=lambda x:-x['score']);a,b=ranked[:2]
 status='read' if a['words']>=3 and a['score']>=200 and a['score']>=b['score']*1.15 else 'review'
 return dict(status=status,rotation=a['rotation'] if status=='read' else None,text=a['text'] if status=='read' else None,source_sha256=hashlib.sha256(raw).hexdigest(),attempts=picks)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('page',type=Path);a=p.parse_args()
 try:print(json.dumps(recognize(a.page),sort_keys=True))
 except (ValueError,OSError,subprocess.TimeoutExpired,Image.DecompressionBombError) as e:print(f'TurnRead: {e}',file=sys.stderr);raise SystemExit(2)
