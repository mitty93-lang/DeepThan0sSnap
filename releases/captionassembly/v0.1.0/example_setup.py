"""Build an original two-word spoken fixture using local FFmpeg and Flite."""
import hashlib,json,subprocess,sys,wave
from pathlib import Path
p=Path(sys.argv[1]);p.mkdir()
for i,word in enumerate(("Welcome.","Ready."),1):
    n=f"part{i}.wav"
    subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-f","lavfi","-i",f"flite=text={word}:voice=slt","-ac","1","-ar","16000","-c:a","pcm_s16le",str(p/n)],check=True)
    with wave.open(str(p/n),"rb") as f:d=f.getnframes()/f.getframerate()
    # Manual full-clip cue for a known single word; no ASR accuracy assumed.
    (p/f"part{i}.json").write_text(json.dumps({"sha256":hashlib.sha256((p/n).read_bytes()).hexdigest(),"words":[{"word":word,"start_seconds":0,"end_seconds":int(d*1000)/1000}]}))
(p/"join.json").write_text(json.dumps({"gap_ms":800,"segments":[{"id":f"cue-{i}","wav":f"part{i}.wav","transcript":f"part{i}.json"} for i in (1,2)]}))
