"""Join recorded speech clips and saved word timings into auditable WAV and VTT."""
import argparse,hashlib,io,json,os,re,sys,tempfile,wave
from decimal import Decimal
from pathlib import Path
from cueforge import render

NAME=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,100}\Z")
MAX_AUDIO=48*1024**2
MAX_TRANSCRIPT=1024*1024
def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError("duplicate JSON member")
        out[k]=v
    return out
def decode(b):
    return json.loads(b,parse_float=Decimal,object_pairs_hook=unique)
def sha(b):return hashlib.sha256(b).hexdigest()
def read(root,n,limit):
    if type(n) is not str or not NAME.fullmatch(n):raise ValueError("use simple relative file names")
    p=root/n
    if p.is_symlink() or not p.is_file():raise ValueError("expected a regular named input file")
    with p.open("rb") as f:b=f.read(limit+1)
    if len(b)>limit:raise ValueError("source clip exceeds volume limit")
    return b
def audio(b):
    with wave.open(io.BytesIO(b),"rb") as f:
        n,r,frames,w=f.getnchannels(),f.getframerate(),f.getnframes(),f.getsampwidth()
        if n not in (1,2) or r not in (16000,22050,24000,32000,44100,48000) or frames<=0 or w!=2 or f.getcomptype()!="NONE":
            raise ValueError("only common-rate mono/stereo PCM16 WAV is accepted")
        samples=f.readframes(frames)
        if len(samples)!=frames*n*w:raise ValueError("truncated PCM samples")
        return (n,r,w),frames,samples
def build(manifest):
    root=manifest.parent; raw=read(root,manifest.name,65536);m=decode(raw)
    if type(m) is not dict or set(m)!={"gap_ms","segments"} or type(m["gap_ms"]) is not int or not 0<=m["gap_ms"]<=5000 or type(m["segments"]) is not list or not 1<=len(m["segments"])<=40:
        raise ValueError("expected gap_ms and 1–40 ordered segments")
    ids=set();fmt=None;offset=0; chunks=[];words=[]; segments=[];limits=0;transcript_bytes=0
    for index,s in enumerate(m["segments"]):
        if type(s) is not dict or set(s)!={"id","wav","transcript"} or type(s["id"]) is not str or not NAME.fullmatch(s["id"]) or s["id"] in ids:
            raise ValueError("invalid or repeated segment")
        ids.add(s["id"])
        b=read(root,s["wav"],MAX_AUDIO)
        limits+=len(b)
        if limits>MAX_AUDIO:raise ValueError("total audio volume exceeds limit")
        t=read(root,s["transcript"],MAX_TRANSCRIPT)
        transcript_bytes+=len(t)
        if transcript_bytes>MAX_TRANSCRIPT:raise ValueError("total transcript volume exceeds limit")
        f,n,samples=audio(b)
        if fmt is None:fmt=f
        if f!=fmt:raise ValueError("all clips must have identical PCM properties")
        channels,rate,width=fmt
        if index:
            gap=(m["gap_ms"]*rate+500)//1000
            chunks.append(bytes(gap*channels*width));offset+=gap
        start=offset;seconds=Decimal(n)/rate; shift=Decimal(offset)/rate
        if (offset+n)*channels*width>MAX_AUDIO:raise ValueError("assembled PCM volume exceeds limit")
        d=decode(t)
        if type(d) is not dict or type(d.get("words")) is not list:
            raise ValueError("expected VoiceBridge-compatible word timings")
        source_hash=sha(b)
        for field in ("sha256","input_sha256"):
            if field in d and d[field]!=source_hash:
                raise ValueError("transcript belongs to different audio")
        prior=Decimal(0)
        for row in d["words"]:
            if type(row) is not dict:raise ValueError("invalid word row")
            a,e=(row.get(i) for i in ("start_seconds","end_seconds"))
            if type(a) not in (Decimal,int) or type(e) not in (Decimal,int) or not Decimal(a).is_finite() or not Decimal(e).is_finite() or not prior<=a<e<=seconds:
                raise ValueError("word timings are not ordered and contained in their audio segment")
            words.append({"word":row.get("word"),"start_seconds":a+shift,"end_seconds":e+shift}); prior=e
            if len(words)>10000:raise ValueError("word count exceeds limit")
        chunks.append(samples);offset+=n
        segments.append({"id":s["id"],"first_frame":start,"frame_count":n,"source_wav_sha256":source_hash,"source_transcript_sha256":sha(t),"word_count":len(d["words"])})
    vtt, warnings=render({"words":words})
    out=io.BytesIO()
    with wave.open(out,"wb") as f:
        f.setnchannels(channels);f.setsampwidth(width);f.setframerate(rate)
        f.writeframes(b"".join(chunks))
    wav=out.getvalue(); v=vtt.encode()
    return wav,v,{"schema":"deepthan0ssnap.captionassembly.v1","manifest_sha256":sha(raw),"segments":segments,"channels":channels,"rate":rate,"frames":offset,"assembled_wav_sha256":sha(wav),"captions_vtt_sha256":sha(v),"words":len(words),"caption_warnings":warnings}
def save(output,wav,vtt,result):
    if output.exists() or output.is_symlink():raise ValueError("use a new output folder")
    if not output.parent.is_dir():raise ValueError("output parent must exist")
    with tempfile.TemporaryDirectory(prefix=".captionassembly-",dir=output.parent) as work:
        p=Path(work)/"ready";p.mkdir()
        for n,b in (("assembled.wav",wav),("captions.vtt",vtt),("receipt.json",(json.dumps(result,indent=2)+"\n").encode())):(p/n).write_bytes(b)
        if output.exists():raise ValueError("output folder appeared before completion")
        os.rename(p,output)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("manifest",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
    try:
        wav,v,rec=build(a.manifest);save(a.output,wav,v,rec);print(json.dumps(rec,indent=2));return int(bool(rec["caption_warnings"]))
    except (OSError,ValueError,TypeError,RecursionError,EOFError,wave.Error) as e:
        print("cannot assemble: "+str(e),file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
