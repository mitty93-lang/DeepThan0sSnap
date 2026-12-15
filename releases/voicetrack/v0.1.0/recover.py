"""Recover and verify one cue from a VoiceTrack WAV and its exact composition receipt."""
import argparse,hashlib,json,sys,wave
from pathlib import Path
def bounded(path,limit):
    with path.open('rb') as f:b=f.read(limit+1)
    if len(b)>limit:raise ValueError('receipt exceeds limit')
    return b
def recover(audio,receipt,index,out):
    r=json.loads(bounded(receipt,65536))
    if not isinstance(r['cues'],list) or not 1<=len(r['cues'])<=64 or not 0<=index<len(r['cues']):raise ValueError('unknown cue number')
    with wave.open(str(audio),'rb') as f:
        n=f.getnframes()
        if (f.getnchannels(),f.getsampwidth(),f.getframerate())!=(1,2,16000) or n!=r['frames'] or not 0<n<=9600000:raise ValueError('WAV format or frame count mismatch')
        b=f.readframes(n)
    if len(b)!=n*2 or hashlib.sha256(b).hexdigest()!=r['pcm_sha256']:raise ValueError('composition digest mismatch')
    c=r['cues'][index];start=c['start_frame'];size=c['speech_frames']
    if type(start) is not int or type(size) is not int or not 0<=start<start+size<=n:raise ValueError('invalid cue bounds')
    end=c['window_end_frame']
    if type(end) is not int or not start+size<=end<=n:raise ValueError('cue exceeds declared window')
    segment=b[2*start:2*(start+size)]
    if hashlib.sha256(segment).hexdigest()!=c['pcm_sha256']:raise ValueError('cue digest mismatch')
    with out.open('xb') as f:
        with wave.open(f,'wb') as w:w.setparams((1,2,16000,0,'NONE','not compressed'));w.writeframes(segment)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('wav',type=Path);p.add_argument('receipt',type=Path);p.add_argument('cue',type=int,help='zero-based cue number');p.add_argument('output',type=Path)
    a=p.parse_args();recover(a.wav,a.receipt,a.cue,a.output)
if __name__=='__main__':
    try:main()
    except (OSError,ValueError,KeyError,TypeError,RecursionError,EOFError,wave.Error) as e:print(f'VoiceTrack: {e}',file=sys.stderr);raise SystemExit(2)
