# CueSlice v0.1.0
Create a playable frame-exact audio excerpt and a matching caption track from saved PCM WAV and plain WebVTT. CueSlice clips cues at cut boundaries, rebases them to the start of the excerpt and writes a JSON digest receipt for both deliverables. Unlike CaptionAssembly, it cuts one section from existing media; unlike CaptionDelivery, it generates two new files.

**DS-CAP-05-05: Speech-to-text and text-to-speech APIs.** This is offline use of already captioned speech, not another transcription engine. Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

Python 3.11+ for clipping. In the following example only fixture generation needs FFmpeg with libflite, for two original illustrative spoken phrases:

    python speech_fixture.py demo
    python cueslice.py demo/pair.wav demo/pair.vtt excerpt --start-ms 500 --end-ms 4500
    python oracle.py demo excerpt

For your own pair, use PCM WAV and WebVTT produced by CueForge, with full HH:MM:SS.mmm timing lines, plain cue blocks, no cue IDs or styling, and no overlapping or out-of-audio cues. Cut boundaries are integer milliseconds and must coincide with audio samples. WAV is bounded to 30 MB, VTT to 500 kB; destination must be a new directory. Exit 0 creates excerpt.wav, excerpt.vtt and receipt.json; exit 2 indicates error. Invalid cue/clip input is detected before output creation. As with any local write, interrupted storage can leave a partial destination; verify its receipt before use. Independent source frames and expected VTT are checked by the supplied oracle. Fixtures contain locally generated speech, not real recordings or provider calls.

Verify python -B -m unittest -v and sha256sum -c SHA256SUMS; rebuild with python package.py ../rebuilt.zip.
