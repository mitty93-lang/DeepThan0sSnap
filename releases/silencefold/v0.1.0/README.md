# SilenceFold v0.1.0

**DS-CAP-05-05: Speech-to-text and text-to-speech APIs.** This increment prepares audio for offline speech workflows; it does not transcribe audio or identify speakers.

## About

SilenceFold shortens sustained quiet in an archived PCM WAV, retaining a guard at both ends. It copies all retained samples unchanged and produces a sidecar that translates a frame in the shortened recording back to its original position. Use that map when reviewing a shorter recording while keeping references to the source. Unlike timestamp-based clipping, the tool finds quiet spans from actual samples rather than subtitles or user-entered time ranges.

## Quick start

Python 3.10+ and no extra packages:

    python fixture.py demo.wav
    python silencefold.py fold demo.wav shortened
    python oracle.py demo.wav shortened
    python silencefold.py lookup shortened/frame-map.json 3200

Open shortened/folded.wav in any WAV player. Use output frame numbers starting at zero. Half-open intervals in frame-map.json are measured in PCM frames, not seconds or channel samples. The demo uses genuine openly licensed speech and a deliberately inserted one-second silence; the oracle prints the exact join frame to try with lookup.

The defaults require at least 350 ms of quiet measured in 10-ms blocks and retain 80 ms of each edge. The quiet threshold is a per-sample signed amplitude magnitude in both channels. Set threshold, block-ms, min-ms and keep-ms explicitly to change the policy, with a double hyphen before each option. Times must land on exact frames. Use mono or stereo RIFF/WAVE with uncompressed signed 16-bit PCM at 8,000–96,000 Hz. No automatic conversion, resampling, voice activity recognition, or spoken content filtering. Low-amplitude material can be affected, so keep the source and choose your threshold with care. Results do not modify or replace the source.

## Verification

The tool rejects malformed files, invalid policies or frame lookups, and existing destinations. It limits inputs to 24 MiB and rejects exceptionally fragmented runs rather than generating an oversized map. Reproduce the included source-citation example with the independent byte-level oracle and seven tests.

Technical references: [Microsoft RIFF/WAVE](https://learn.microsoft.com/en-us/windows/win32/xaudio2/resource-interchange-file-format--riff-), [Python wave](https://docs.python.org/3/library/wave.html), and [audio fixture license](LICENSE-AUDIO.md).

Framework and project direction: **Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.** Original code MIT.
