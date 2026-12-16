"""Transcribe local PCM speech into an exact, reviewable caption package."""
import argparse,hashlib,io,json,os,sys,tempfile,zipfile
from pathlib import Path
from decimal import Decimal
from voice import transcribe
from cueforge import render
MAX=4_000_000
def sha(b):return hashlib.sha256(b).hexdigest()
def export(audio,target):
 with audio.open('rb') as f:raw=f.read(MAX+1)
 if len(raw)>MAX:raise ValueError('input exceeds 4 MB')
 speech=transcribe(raw);result=render(json.loads(json.dumps(speech),parse_float=Decimal))
 if isinstance(result,tuple):result=result[0]
 if not isinstance(result,str) or not result.startswith('WEBVTT'):raise ValueError('unexpected caption renderer result')
 if not speech['words']:raise ValueError('no recognized audible words; review the recording')
 files={'captions.vtt':result.encode(),'transcript.json':(json.dumps(speech,sort_keys=True,indent=2)+'\n').encode()}
 receipt=dict(audio_sha256=sha(raw),members={k:sha(v) for k,v in files.items()},recognized_words=len(speech['words']),review_required=True)
 files['receipt.json']=(json.dumps(receipt,sort_keys=True,indent=2)+'\n').encode()
 with tempfile.NamedTemporaryFile(dir=target.parent,prefix='.captionrun-',delete=False) as handle:
  tmp=Path(handle.name)
 try:
  with zipfile.ZipFile(tmp,'w') as z:
   for k,v in sorted(files.items()):z.writestr(zipfile.ZipInfo(k,(2026,12,16,0,0,0)),v)
  os.link(tmp,target)
 finally:tmp.unlink(missing_ok=True)
 return receipt
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('wav',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
 print(json.dumps(export(a.wav,a.output),sort_keys=True))
if __name__=='__main__':
 try:main()
 except (OSError,ValueError,KeyError,TypeError,ImportError,RuntimeError,EOFError) as e:print(f'CaptionRun: {e}',file=sys.stderr);raise SystemExit(2)
