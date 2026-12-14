"""Create a phrase-pair fixture with offline FFmpeg/Flite; no model service."""
from pathlib import Path
import subprocess
import sys
import wave
p=Path(sys.argv[1])
p.mkdir()
for name,phrase in (("a","Welcome to the archive."),("b","The reading room opens on Monday.")):
    subprocess.run(["ffmpeg","-nostdin","-v","error","-f","lavfi","-i",f"flite=text={phrase}",
                    "-ar","16000","-ac","1","-c:a","pcm_s16le",str(p/f"{name}.wav")],check=True)
rate=16000
with wave.open(str(p/"pair.wav"),"wb") as out:
    out.setparams((1,2,rate,0,"NONE","not compressed"))
    for name in ("a","b"):
        with wave.open(str(p/f"{name}.wav"),"rb") as src:
            assert src.getnframes()<=rate*4
            out.writeframes(src.readframes(src.getnframes())+bytes(2*(rate*4-src.getnframes())))
(p/"pair.vtt").write_text("WEBVTT\n\n00:00:00.000 --> 00:00:04.000\nWelcome to the archive.\n\n00:00:04.000 --> 00:00:08.000\nThe reading room opens on Monday.\n",encoding="utf-8")
(p/"bad.vtt").write_text("WEBVTT\n\n00:00:01.000 --> 00:00:09.000\nCue exceeds audio.\n",encoding="utf-8")
