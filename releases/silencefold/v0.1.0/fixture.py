"""Compose a frame-aligned test from genuine upstream speech and a known pause."""
import io
from pathlib import Path
import sys
import wave

p=Path(__file__).with_name('0_jackson_0.wav')
with wave.open(str(p),'rb') as f:
    if (f.getframerate(),f.getnchannels(),f.getsampwidth())!=(8000,1,2):
        raise ValueError('upstream PCM format changed')
    n=f.getnframes()
    original=f.readframes(n)
marker=(256).to_bytes(2,'little',signed=True)
first=marker*80+original+marker*(80+(-n)%80)
a=Path(sys.argv[1])
with a.open('xb') as raw, wave.open(raw,'wb') as f:
    f.setparams((1,2,8000,0,'NONE','not compressed'))
    f.writeframes(first+bytes(16000)+first)
