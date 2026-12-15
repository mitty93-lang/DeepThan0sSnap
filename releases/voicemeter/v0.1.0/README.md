# VoiceMeter v0.1.0

Check a locally saved mono or stereo speech input before transcription. VoiceMeter measures per-channel peaks and RMS in dBFS, mean PCM offset, and full-scale sample runs with exact frame ranges and timestamps.

```sh
python voicemeter.py calibration.wav
python voicemeter.py calibration.wav --min-run 2 --fail-on-saturation
```

Python 3.11+ standard library; signed 16-bit PCM WAV at 8–192 kHz. The original analytic calibration signal has five full-scale left samples in frame intervals [1,3) and [4,7), a clean right channel, and right RMS −12.041200 dBFS. Full-scale values indicate sample saturation, not proof of analog clipping or transcription quality. Silent dBFS is JSON null. The optional gate returns 1 with results when a qualifying run exists. Invalid files return 2 without a report. Channel totals remain exact even if more than 200 ranges exist. VoiceMeter does not alter audio or connect to a provider.

Verify with `python -m unittest -v`; rebuild with `python package.py ../VoiceMeter.zip`.

Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. MIT.
