"""Measure sample peaks and contiguous saturation runs in a local PCM WAV."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import sys
import wave

MAX_BYTES=128<<20
RUN_CAP=200

def dbfs(value,scale):
    return round(20*math.log10(value/scale),6) if value else None

def inspect(path,min_run):
    with path.open('rb') as f:
        if not 44<=f.seek(0,2)<=MAX_BYTES:
            raise ValueError('WAV size outside 44 bytes to 128 MiB')
        f.seek(0)
        digest=hashlib.file_digest(f,'sha256').hexdigest()
        f.seek(0)
        with wave.open(f,'rb') as wav:
            ch,width,rate,total=wav.getnchannels(),wav.getsampwidth(),wav.getframerate(),wav.getnframes()
            if wav.getcomptype()!='NONE' or ch not in (1,2) or width!=2 or not 8000<=rate<=192000 or total<1:
                raise ValueError('expected mono/stereo signed 16-bit PCM at 8–192 kHz')
            acc=[dict(peak=0,sum=0,energy=0,saturated=0,start=None,runs=[],count=0) for _ in range(ch)]
            pos=0
            def close(s,end):
                a=s['start']
                if a is not None and end-a>=min_run:
                    s['count']+=1
                    if len(s['runs'])<RUN_CAP:
                        s['runs'].append(dict(start_frame=a,end_frame_exclusive=end,start_seconds=round(a/rate,9),end_seconds=round(end/rate,9)))
                s['start']=None
            while pos<total:
                n=min(total-pos,8192)
                data=wav.readframes(n)
                if len(data)!=n*ch*width:
                    raise ValueError('truncated PCM data')
                for i,frame in enumerate(struct.iter_unpack('<'+'h'*ch,data),pos):
                    for s,x in zip(acc,frame):
                        s['peak']=max(abs(x),s['peak'])
                        s['sum']+=x;s['energy']+=x*x
                        if x in (-32768,32767):
                            s['saturated']+=1
                            if s['start'] is None:
                                s['start']=i
                        elif s['start'] is not None:
                            close(s,i)
                pos+=n
            channels=[]
            for index,s in enumerate(acc,1):
                close(s,total)
                channels.append(dict(channel=index,peak_sample=s['peak'],peak_dbfs=dbfs(s['peak'],32768),
                    rms_dbfs=dbfs(math.sqrt(s['energy']/total),32768),mean_sample=round(s['sum']/total,6),
                    saturation_samples=s['saturated'],qualifying_runs=s['count'],first_runs=s['runs'],
                    omitted_runs=max(0,s['count']-RUN_CAP)))
            return dict(source_sha256=digest,sample_rate=rate,frames=total,duration_seconds=round(total/rate,9),
                minimum_run_frames=min_run,channels=channels)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('wav',type=Path)
    p.add_argument('--min-run',type=int,default=2)
    p.add_argument('--fail-on-saturation',action='store_true')
    a=p.parse_args()
    try:
        if not 1<=a.min_run<=1000000:
            raise ValueError('min-run must be between 1 and 1000000')
        result=inspect(a.wav,a.min_run)
        print(json.dumps(result,indent=2,allow_nan=False))
        return int(a.fail_on_saturation and any(c['qualifying_runs'] for c in result['channels']))
    except (ValueError,OSError,EOFError,wave.Error,struct.error) as e:
        print(f'VoiceMeter: {e}',file=sys.stderr)
        return 2
if __name__=='__main__':
    raise SystemExit(main())
