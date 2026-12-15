"""Build one offline PCM narration from an explicitly timed cue sheet."""
import argparse,hashlib,json,re,subprocess,sys,tempfile,wave
from pathlib import Path
RATE=16000
def sha(b):return hashlib.sha256(b).hexdigest()
def build(cues,output,voice="slt"):
    if voice not in {"slt"}:raise ValueError("unsupported installed voice")
    if not isinstance(cues,list) or not 1<=len(cues)<=64:raise ValueError('choose up to 64 cues')
    prior=0
    for c in cues:
        start,end,text=(c[k] for k in ('start_ms','end_ms','text'))
        if type(start) is not int or type(end) is not int or not prior<=start<end<=600000:raise ValueError('unordered, overlapping or invalid cue window')
        if not isinstance(text,str) or not re.fullmatch(r'[A-Za-z0-9 ,.!?;-]{1,250}',text) or not text.strip():raise ValueError('invalid cue text')
        prior=end
    result=[];final=bytearray(prior*32)
    with tempfile.TemporaryDirectory() as d:
        d=Path(d)
        for c in cues:
            text=d/'cue.txt';text.write_text(c['text'],encoding='ascii')
            p=subprocess.run(['ffmpeg','-nostdin','-v','error','-f','lavfi','-i',f'flite=textfile=cue.txt:voice={voice}','-ar',str(RATE),'-ac','1','-f','s16le','pipe:1'],cwd=d,capture_output=True,timeout=15)
            if p.returncode or not p.stdout or len(p.stdout)%2:raise ValueError('local flite synthesis failed')
            start=c['start_ms']*16;end=c['end_ms']*16;size=len(p.stdout)//2
            if size>end-start:raise ValueError('synthesized cue exceeds window')
            final[start*2:start*2+len(p.stdout)]=p.stdout
            result.append(dict(start_frame=start,speech_frames=size,window_end_frame=end,pcm_sha256=sha(p.stdout)))
    with output.open('xb') as output:
        with wave.open(output,'wb') as w:w.setparams((1,2,RATE,0,'NONE','not compressed'));w.writeframes(final)
    return dict(voice=voice,sample_rate=RATE,frames=len(final)//2,pcm_sha256=sha(final),cues=result)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('cues',type=Path);p.add_argument('output',type=Path);p.add_argument('--voice',choices=("slt",),default='slt');a=p.parse_args()
    with a.cues.open('rb') as f:b=f.read(64_001)
    if len(b)>64000:raise ValueError('cue sheet too large')
    print(json.dumps(build(json.loads(b),a.output,a.voice),sort_keys=True))
if __name__=='__main__':
    try:main()
    except (OSError,ValueError,KeyError,TypeError,RecursionError,subprocess.TimeoutExpired) as e:print(f'VoiceTrack: {e}',file=sys.stderr);raise SystemExit(2)
