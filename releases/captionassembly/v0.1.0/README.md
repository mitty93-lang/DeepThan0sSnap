# CaptionAssembly v0.1.0
CaptionAssembly joins separately recorded speech clips and their saved word timings into one playable WAV and WebVTT caption track. Course and accessibility producers can assemble a lesson from finished clips without manually shifting captions or introducing timing drift. It uses actual PCM frame counts for each offset, adds an optional silence gap, and creates a digest receipt that binds each input and both outputs.

**DS-CAP-05-05: Speech-to-text and text-to-speech APIs**, production handoff for saved timestamped speech. Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. MIT original software, including same-creator CueForge.

With Python 3.11+ and FFmpeg built with the Flite filter for the optional sample, run:
~~~text
python example_setup.py demo
python captionassembly.py demo/join.json delivery
~~~
The sample generates two original spoken single-word clips locally, then merges them into one WAV with two validated caption cues; the manual example word boundaries are not claimed to be ASR output. The main program itself does not require FFmpeg. Supply WAV clips with ordered clip-local timings and identical mono or stereo PCM16 settings, plus saved VoiceBridge-compatible word-time JSON. Clips must be regular basenames beside the manifest. If the transcript supplies the VoiceBridge sha256 field or an input_sha256 field, the digest must match its clip. The destination folder must not exist. Audio and VTT outputs are written only after all inputs pass format and timing validation. The tool performs no recognition, cloud calls, automatic listening or file upload.

See the [W3C WebVTT specification](https://www.w3.org/TR/webvtt1/) and [FFmpeg Flite filter reference](https://ffmpeg.org/ffmpeg-filters.html#flite). No dependency binaries or third-party audio are bundled. Test with `python -B -m unittest -v`.
