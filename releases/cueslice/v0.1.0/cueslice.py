"""Make a sample-exact WAV excerpt and rebase its plain WebVTT cues."""
from argparse import ArgumentParser
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import sys
import wave


STAMP=r"(\d{2,}):([0-5]\d):([0-5]\d)\.(\d{3})"
def parse(s):
    m=re.fullmatch(STAMP,s)
    if not m or len(m[1])>3: raise ValueError("invalid cue time")
    h,mi,se,ms=map(int,m.groups())
    return ((60*h+mi)*60+se)*1000+ms


def format_time(ms):
    seconds,milli=divmod(ms,1000)
    minutes,sec=divmod(seconds,60)
    hours,minu=divmod(minutes,60)
    return f"{hours:02d}:{minu:02d}:{sec:02d}.{milli:03d}"


def captions(text,start,end,length):
    normalized=text.replace("\r\n","\n")
    lines=normalized.strip().split("\n\n")
    if not lines or lines[0]!="WEBVTT": raise ValueError("expected plain WebVTT header")
    out=["WEBVTT"]
    last=0
    for block in lines[1:]:
        timing,sep,body=block.partition("\n")
        pieces=timing.split(" --> ")
        if len(pieces)!=2 or not sep or not body.strip() or "-->" in body:
            raise ValueError("unsupported cue settings or text")
        a,b=map(parse,pieces)
        if a<last or b<=a or b*length[1]>length[0]*1000:
            raise ValueError("unsorted, overlapping or out-of-audio cue")
        last=b
        lo,hi=max(a,start),min(b,end)
        if lo<hi:
            out.append(f"{format_time(lo-start)} --> {format_time(hi-start)}\n{body}")
    return ("\n\n".join(out)+"\n").encode(),len(out)-1


def slice_pair(wav,vtt,start,end):
    if not 0<=start<end: raise ValueError("invalid excerpt window")
    target=io.BytesIO()
    with wave.open(io.BytesIO(wav),"rb") as f:
        frames,rate=f.getnframes(),f.getframerate()
        lo,hi=start*rate,end*rate
        if lo%1000 or hi%1000 or hi//1000>frames:
            raise ValueError("cut must align to a PCM sample and remain inside audio")
        cut=hi//1000-lo//1000
        f.setpos(lo//1000)
        patch=f.readframes(cut)
        if len(patch)!=cut*f.getsampwidth()*f.getnchannels():
            raise ValueError("truncated PCM frames")
        new_vtt,cues=captions(vtt.decode("utf-8"),start,end,(frames,rate))
        with wave.open(target,"wb") as w:
            w.setparams(f.getparams()); w.writeframes(patch)
    return target.getvalue(),new_vtt,dict(frames=cut,sample_rate=rate,cues=cues,start_ms=start,end_ms=end)


def bounded(path,limit):
    with path.open("rb") as f: v=f.read(limit+1)
    if len(v)>limit: raise ValueError("input size limit")
    return v


def main():
    ap=ArgumentParser(description=__doc__)
    for arg in ("wav","vtt","destination"): ap.add_argument(arg,type=Path)
    ap.add_argument("--start-ms",type=int,required=True)
    ap.add_argument("--end-ms",type=int,required=True)
    a=ap.parse_args()
    try:
        w,v,receipt=slice_pair(bounded(a.wav,30_000_000),bounded(a.vtt,500_000),a.start_ms,a.end_ms)
        receipt.update(wav_sha256=sha256(w).hexdigest(),vtt_sha256=sha256(v).hexdigest())
        a.destination.mkdir()
        (a.destination/"excerpt.wav").write_bytes(w)
        (a.destination/"excerpt.vtt").write_bytes(v)
        (a.destination/"receipt.json").write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    except (OSError,ValueError,EOFError,wave.Error):
        print("Input or output error: verify the source, cut boundaries and unused destination.",file=sys.stderr)
        return 2
    return 0


if __name__=="__main__":
    sys.exit(main())
