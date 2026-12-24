# CueForge v0.1.0

CueForge takes timestamped words from VoiceBridge or a compatible transcription export and produces WebVTT captions. It groups words into readable cues, tries balanced two-line breaks, and splits at long pauses. Use it to turn a transcript into a browser caption track or prepare captions for human review without sending the transcript to another service.

`python3 cueforge.py example.json > captions.vtt`

Supply UTF-8 JSON with a `words` array. Each entry has `word`, `start_seconds` and `end_seconds`. Word times must be non-overlapping, ordered and positive after rounding to milliseconds. Blank transcripts yield a valid empty track. The included sample illustrates the exact VoiceBridge word shape. The CLI writes only WebVTT to stdout; keep stderr separate if redirecting.

Defaults are 42 characters per line, a 5.5-second target maximum per cue, and a new cue for pauses of 0.75 seconds or more. Change these with `--width`, `--duration-ms` and `--gap-ms`. The tool retains a single exceptionally long word and reports its cue number rather than deleting or breaking the word. Width is counted in Unicode code points, not display pixels. The program preserves supplied times and words, with WebVTT character escaping. It does not diarize, transcribe, resynchronize video, or decide whether a transcript is accurate.

This release covers caption export downstream of DS-CAP-05-05, Speech-to-text and text-to-speech APIs. See the [W3C WebVTT format](https://www.w3.org/TR/webvtt1/). Verify with `sha256sum -c SHA256SUMS` and `python3 -B -m unittest -v`; rebuild with `python3 package.py ../rebuilt.zip`. The original software is MIT licensed.

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
