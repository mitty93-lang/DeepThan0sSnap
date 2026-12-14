"""Independent end-to-end checks of the spoken-sample excerpt artifacts."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import wave
p,d=map(Path,sys.argv[1:])
source=p/"pair.wav"; output=d/"excerpt.wav"
with wave.open(str(source)) as orig,wave.open(str(output)) as cut:
    assert cut.getframerate()==16000
    assert cut.getnframes()==64000
    orig.setpos(8000)
    frames=orig.readframes(64000)
    assert frames==cut.readframes(64000) and any(frames[:56000]) and any(frames[112000:])
expected="WEBVTT\n\n00:00:00.000 --> 00:00:03.500\nWelcome to the archive.\n\n00:00:03.500 --> 00:00:04.000\nThe reading room opens on Monday.\n"
assert (d/"excerpt.vtt").read_text()==expected
r=json.loads((d/"receipt.json").read_text())
assert r["wav_sha256"]==sha256(output.read_bytes()).hexdigest()
assert r["vtt_sha256"]==sha256(expected.encode()).hexdigest()
assert r["cues"]==2
print("Accepted 64,000 exact speech PCM frames at 16 kHz; two clipped/rebased cues; both output hashes verified.")
