"""Shorten sustained quiet in signed 16-bit PCM and map every retained frame."""
import argparse
from array import array
import hashlib
import io
import json
from pathlib import Path
import sys
import wave

BOUNDS=24*1024*1024

def hash_bytes(x): return hashlib.sha256(x).hexdigest()

def parse(raw):
    if len(raw)>BOUNDS:raise ValueError('WAV exceeds 24 MiB input cap')
    with wave.open(io.BytesIO(raw),'rb') as f:
        if f.getsampwidth()!=2 or f.getcomptype()!='NONE' or f.getnchannels() not in (1,2):
            raise ValueError('choose mono or stereo uncompressed PCM with 16-bit samples')
        n,rate,ch=f.getnframes(),f.getframerate(),f.getnchannels()
        if not 8000<=rate<=96000 or not n or n*2*ch>BOUNDS:
            raise ValueError('unsupported sample rate, empty recording or declared frame budget exceeded')
        data=f.readframes(n)
        if len(data)!=n*2*ch:raise ValueError('truncated WAV data')
    return data,rate,ch,n

def wav(data,rate,ch):
    b=io.BytesIO()
    with wave.open(b,'wb') as f:
        f.setparams((ch,2,rate,0,'NONE','not compressed'))
        f.writeframes(data)
    return b.getvalue()

def fold(raw,threshold=48,block_ms=10,min_ms=350,keep_ms=80):
    if (type(threshold) is not int or not 0<=threshold<=8192 or not 1<=block_ms<=100
          or not block_ms<=min_ms<=20000 or not 0<=keep_ms<=10000 or 2*keep_ms>=min_ms):
        raise ValueError('invalid quiet-run threshold, block size, or guard duration')
    pcm,hz,ch,n=parse(raw)
    def frames(ms):
        x,m=divmod(hz*ms,1000)
        if m:raise ValueError('policy times must align with complete PCM frames')
        return x
    stride,min_len,guard=map(frames,(block_ms,min_ms,keep_ms))
    vals=array('h'); vals.frombytes(pcm)
    if sys.byteorder!='little': vals.byteswap()
    cuts=[]; start=None
    for i in range(0,n,stride):
        end=min(i+stride,n)
        quiet=all(-threshold<=v<=threshold for v in vals[i*ch:end*ch])
        if quiet and start is None:start=i
        if (not quiet or end==n) and start is not None:
            stop=end if quiet else i
            if stop-start>=min_len:cuts.append((start+guard,stop-guard))
            start=None
    pieces=[];mapping=[];front=0;output_head=0
    for left,right in cuts+[(n,n)]:
        if left>front:
            fragment=pcm[front*ch*2:left*ch*2]
            pieces.append(fragment)
            count=left-front
            mapping.append({'input_start':front,'input_end':left,'output_start':output_head,'output_end':output_head+count})
            output_head+=count
        front=right
    if len(mapping)>2000:raise ValueError("too many separate retained spans; increase the minimum quiet duration")
    if not output_head:raise ValueError('the policy would remove every frame; retain a guard or use a different threshold')
    out=wav(b''.join(pieces),hz,ch)
    receipt={'schema':'deepthan0ssnap.silencefold.v1','attribution':'Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC',
             'sample_rate_hz':hz,'channels':ch,'input_frames':n,'output_frames':output_head,
             'input_sha256':hash_bytes(raw),'output_sha256':hash_bytes(out),
             'quiet_peak_sample_threshold':threshold,'analysis_block_frames':stride,'minimum_run_frames':min_len,
             'retained_guard_frames':guard,
             'retained':mapping,'removed':[{'input_start':a,'input_end':b} for a,b in cuts]}
    return out,receipt

def lookup(doc,index):
    if doc.get('schema')!='deepthan0ssnap.silencefold.v1' or type(index) is not int or not 0<=index<doc['output_frames']:
        raise ValueError('lookup index is outside retained output frames')
    expected=0; prev=0; src=None
    for item in doc['retained']:
        a,b,c,d=(item[k] for k in ('input_start','input_end','output_start','output_end'))
        if (any(type(v) is not int for v in (a,b,c,d)) or not prev<=a<b<=doc['input_frames']
            or c!=expected or d-c!=b-a):
            raise ValueError('retained coordinate ranges are not contiguous and length-preserving')
        if c<=index<d: src=a+index-c
        prev=b;expected=d
    if src is None or expected!=doc['output_frames']:raise ValueError('map does not cover output frames')
    return src

def read(p,cap):
    with p.open('rb') as f:return f.read(cap+1)

def cli():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='command',required=True)
    a=sub.add_parser('fold');a.add_argument('wav',type=Path);a.add_argument('output',type=Path)
    for n,d in [('threshold',48),('block-ms',10),('min-ms',350),('keep-ms',80)]:a.add_argument('--'+n,type=int,default=d)
    a=sub.add_parser('lookup');a.add_argument('map',type=Path);a.add_argument('output_frame',type=int)
    a=p.parse_args()
    try:
        if a.command=='fold':
            pcm,doc=fold(read(a.wav,BOUNDS),a.threshold,a.block_ms,a.min_ms,a.keep_ms)
            mesh=(json.dumps(doc,indent=2,sort_keys=True)+'\n').encode()
            a.output.mkdir()
            for name,data in [('folded.wav',pcm),('frame-map.json',mesh)]:
                with (a.output/name).open('xb') as f:f.write(data)
        else:
            raw=read(a.map,1_000_000)
            if len(raw)>1_000_000:raise ValueError('map exceeds one megabyte')
            print(json.dumps({'output_frame':a.output_frame,'input_frame':lookup(json.loads(raw),a.output_frame)}))
    except (ValueError, OSError, EOFError, wave.Error, KeyError, TypeError, AttributeError) as e:
        print(f'SilenceFold: {e}',file=sys.stderr); return 2
    return 0

if __name__=='__main__':raise SystemExit(cli())
