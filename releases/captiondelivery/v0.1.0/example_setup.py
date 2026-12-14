"""Create the tiny analytic PCM timing fixture in a new folder."""
import io
import json
from pathlib import Path
import sys
import wave
from captiondelivery import sha

def assets(vtt=None, warnings=None):
    w=io.BytesIO()
    with wave.open(w,"wb") as f:
        f.setparams((1,2,8000,0,"NONE","not compressed"));f.writeframes(bytes(32000))
    wav=w.getvalue()
    vtt=vtt if vtt is not None else b"WEBVTT\n\n00:00.000 --> 00:01.000\nA &amp; B\n\n00:01.300 --> 00:02.200\nThe reading rate is long\n"
    receipt=json.dumps(dict(schema="deepthan0ssnap.captionassembly.v1",frames=16000,rate=8000,channels=1,
        assembled_wav_sha256=sha(wav),captions_vtt_sha256=sha(vtt),caption_warnings=warnings or [])).encode()
    policy=json.dumps(dict(receipt_sha256=sha(receipt),max_chars_per_second=20,min_duration_ms=500,max_chars_per_line=18,require_cues=True)).encode()
    return wav,vtt,receipt,policy

if __name__=="__main__":
    p=Path(sys.argv[1]);p.mkdir()
    for name,data in zip(("audio.wav","captions.vtt","receipt.json","policy.json"),assets()):(p/name).write_bytes(data)
