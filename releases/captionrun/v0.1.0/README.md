# CaptionRun v0.1.0: local audio to reviewable captions

DS-CAP-05-05 Speech-to-text and text-to-speech APIs. Convert an English mono, signed PCM 16 kHz WAV into one atomic review ZIP with timestamped JSON transcript, WebVTT captions and a receipt linking input and deliverable SHA-256 hashes. This combines real local VoiceBridge speech recognition and CueForge formatting without requiring file juggling or a provider account. The release preserves strict millisecond timing through decimal conversion; it never claims unreviewed caption accuracy.

    python -m pip install -r requirements.txt
    python captionrun.py recording.wav captions.zip
    python qualify.py

The optional deterministic qualification creates fresh speech from original frozen prompts using FFmpeg's installed Flite SLT voice and transcribes it with the same local PocketSphinx version. See qualification.json for measured word edits and case-level evidence. It does not measure human speech or establish human listening quality; captions always require review. Missing speech, malformed WAV, wrong format or an existing destination are rejected without writing a new ZIP. The public archive contains no voices, corpus audio, evaluator weights, or third-party speech recordings. Original software and its reused MIT VoiceBridge/CueForge components credited to Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. [WebVTT](https://www.w3.org/TR/webvtt1/) and [PocketSphinx](https://github.com/cmusphinx/pocketsphinx).
