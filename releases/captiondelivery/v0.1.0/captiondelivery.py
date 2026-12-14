"""Verify an offline CaptionAssembly handoff without exposing the caption text."""
import argparse
import hashlib
import html
import io
import json
from pathlib import Path
import re
import wave

TIME=r"(?:(?P<{p}h>[0-9]{{2,6}}):)?(?P<{p}m>[0-5][0-9]):(?P<{p}s>[0-5][0-9])\.(?P<{p}ms>[0-9]{{3}})"
ARROW=re.compile(TIME.format(p="a")+r" --> "+TIME.format(p="b"))
HEX=re.compile("[a-f0-9]{64}")
def sha(b):return hashlib.sha256(b).hexdigest()
def pairs(xs):
    d={}
    for k,v in xs:
        if k in d:raise ValueError("duplicate JSON key")
        d[k]=v
    return d
def integer(x,minv,maxv):
    if type(x) is not int or not minv<=x<=maxv:raise ValueError("integer outside allowed range")
    return x
def gettime(match,p):
    h,m,s,ms=(int(match[p+x] or 0) for x in ("h","m","s","ms"))
    return (3600*h+60*m+s)*1000+ms
def audit(wav,vtt,receipt,policy):
    p=json.loads(policy,object_pairs_hook=pairs)
    if type(p) is not dict or set(p)!={"receipt_sha256","max_chars_per_second","min_duration_ms","max_chars_per_line","require_cues"}:
        raise ValueError("invalid handoff policy")
    pin=p["receipt_sha256"]
    if type(pin) is not str or not HEX.fullmatch(pin) or pin!=sha(receipt):raise ValueError("receipt SHA-256 mismatch")
    speed=integer(p["max_chars_per_second"],1,1000)
    minimum=integer(p["min_duration_ms"],1,10000)
    max_line=integer(p["max_chars_per_line"],1,400)
    if type(p["require_cues"]) is not bool:raise ValueError("invalid require_cues")
    r=json.loads(receipt,object_pairs_hook=pairs)
    if type(r) is not dict or r.get("schema")!="deepthan0ssnap.captionassembly.v1":raise ValueError("expected CaptionAssembly v1")
    if r.get("assembled_wav_sha256")!=sha(wav) or r.get("captions_vtt_sha256")!=sha(vtt):raise ValueError("delivery bytes disagree with the pinned receipt")
    with wave.open(io.BytesIO(wav),"rb") as f:
        frames,rate,channels=f.getnframes(),f.getframerate(),f.getnchannels()
        if not frames or not rate or channels not in (1,2) or f.getsampwidth()!=2:
            raise ValueError("expected nonempty mono/stereo PCM16")
        if len(f.readframes(frames))!=frames*channels*2:raise ValueError("truncated PCM frames")
    if (integer(r.get("frames"),1,2**30),integer(r.get("rate"),1,2**20),integer(r.get("channels"),1,2))!=(frames,rate,channels):
        raise ValueError("receipt audio properties disagree with WAV")
    text=vtt.decode("utf-8-sig").replace("\r\n","\n")
    if "\r" in text or (text!="WEBVTT\n" and not text.startswith("WEBVTT\n\n")):
        raise ValueError("expected CueForge plain WEBVTT header")
    prev=0; records=[]; warnings=[]
    for n,block in enumerate(re.split(r"\n{2,}",text[7:].strip("\n")),1):
        if not block:continue
        lines=block.split("\n")
        if lines[0].isdigit():lines=lines[1:]
        if len(lines)<2 or len(lines)>3 or not ARROW.fullmatch(lines[0]):
            raise ValueError("only plain CueForge timing and one/two text lines are supported")
        m=ARROW.fullmatch(lines[0]);a,b=gettime(m,"a"),gettime(m,"b");t=b-a
        if b<=a:raise ValueError("cue ends before or at start")
        literal=[html.unescape(line) for line in lines[1:]]
        if any(not line or "<" in raw or ">" in raw for raw,line in zip(lines[1:],literal)):
            raise ValueError("inline markup or empty payload is unsupported")
        count=sum(map(len,literal)); flags=[]
        if a<prev:flags.append("overlap_or_out_of_order")
        if b*rate>frames*1000:flags.append("past_audio_end")
        if t<minimum:flags.append("too_short")
        if count*1000>speed*t:flags.append("reading_rate")
        if max(map(len,literal))>max_line:flags.append("line_length")
        prev=max(prev,b)
        records.append(dict(index=n,start_ms=a,end_ms=b,characters=count,flags=flags))
    if p["require_cues"] and not records:warnings.append("empty_caption_track")
    if r.get("caption_warnings"):warnings.append("upstream_caption_warnings")
    return dict(schema="deepthan0ssnap.caption-delivery.v1",ready=not warnings and not any(c["flags"] for c in records),
                wav_frames=frames,wav_rate=rate,receipt_sha256=pin,policy_sha256=sha(policy),cues=records,warnings=warnings)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("audio","captions","receipt","policy"):p.add_argument(k,type=Path)
    a=p.parse_args()
    def read(path,n):
        with path.open("rb") as f:b=f.read(n+1)
        if len(b)>n:raise ValueError("input exceeds limit")
        return b
    try:r=audit(read(a.audio,32*2**20),read(a.captions,2*2**20),read(a.receipt,524288),read(a.policy,65536))
    except (OSError,ValueError,TypeError,RecursionError,EOFError,wave.Error) as e:p.exit(2,"CaptionDelivery: "+str(e)+"\n")
    print(json.dumps(r,indent=2,sort_keys=True));return int(not r["ready"])
if __name__=="__main__":raise SystemExit(main())
