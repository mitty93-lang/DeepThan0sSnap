"""Rotate and OCR an ordered local sequence without losing unreadable pages."""
import argparse,json,sys,subprocess
from pathlib import Path
from PIL import Image
from turnread import recognize
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('pages',nargs='+',type=Path);a=p.parse_args()
 if len(a.pages)>16 or len({x.name for x in a.pages})!=len(a.pages):raise ValueError('choose at most 16 unique page basenames')
 rows=[]
 for i,f in enumerate(a.pages,1):
  try:r=recognize(f)
  except (OSError,ValueError,Image.DecompressionBombError,subprocess.TimeoutExpired) as e:r=dict(status='invalid',text=None,error=type(e).__name__)
  rows.append(dict(page=i,file=f.name,**r))
 complete=all(r['status']=='read' for r in rows)
 print(json.dumps(dict(pages=rows,complete=complete),sort_keys=True))
 return 0 if complete else 1
if __name__=='__main__':
 try:raise SystemExit(main())
 except ValueError as e:print(f'TurnRead: {e}',file=sys.stderr);raise SystemExit(2)
