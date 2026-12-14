# VoiceBridge v0.1.0

VoiceBridge turns spoken English into timestamped text and turns text into a playable WAV file. Developers can add voice input to an offline desktop tool or build read-aloud prompts without sending recordings or text to a cloud service. It ships a command-line tool and a localhost API with the same input rules.

This release delivers two usable workflows for DeepThan0sSnap catalogue entry **DS-CAP-05-05, Speech-to-text and text-to-speech APIs**. Open source makes the interface auditable and usable without an API account or per-request fees. Developed by Synthicsoft Labs LLC under the direction of **Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC**.

## Quick start

Install Python 3.11 or newer and FFmpeg built with the `flite` filter. The release was tested on Linux with Python 3.12 and FFmpeg 7.1.6. Confirm your FFmpeg build with `ffmpeg -hide_banner -filters` (look for `flite`).

```sh
python -m pip install -r requirements.txt
printf 'Go forward ten meters.' > prompt.txt
python voice.py speak prompt.txt speech.wav
python voice.py transcribe speech.wav
```

Normalize an existing recording before transcription:

```sh
ffmpeg -i recording.wav -ac 1 -ar 16000 -c:a pcm_s16le normalized.wav
```

Start the network API in one terminal and call it from another:

```sh
python voice.py serve --port 8769
```

```sh
curl --fail -H 'Content-Type: application/json' \
  --data '{"text":"The report is ready.","voice":"slt"}' \
  http://127.0.0.1:8769/v1/speech -o api-voice.wav
curl --fail -H 'Content-Type: audio/wav' --data-binary @api-voice.wav \
  http://127.0.0.1:8769/v1/transcriptions
```

## Inputs and outputs

- `POST /v1/transcriptions`: send up to 120 seconds of mono 16-bit PCM WAV at 16 kHz. Returns US English text, word time bounds, input duration, SHA-256 and engine name. Silence can return empty text.
- `POST /v1/speech`: send a JSON object with 1–3,000 ASCII characters of English `text` and optional `voice` (`slt`, `rms`, `kal16`). Returns a WAV with an `X-Content-SHA256` header. Synthesis longer than 120 seconds is rejected rather than silently clipped.
- `GET /health`: returns the API version, language and configured voice choices. It checks the HTTP process, not engine availability.
- Errors use named HTTP status codes and a JSON `error` string. The API binds to IPv4 loopback, accepts ordinary local clients, processes one request at a time and disables request logging and caching. Transcription audio stays in memory; synthesis uses a temporary directory removed after the request. CLI output files are never overwritten.

Recognition uses the bundled PocketSphinx US English acoustic and language models. Test recognition with your accents, recording conditions and vocabulary before relying on it for a particular workflow. The clean reference utterance decoded exactly; a synthesized version produced one wrong word. See TEST-RESULTS.txt for the independently replayable evidence.

## Verification and credits

Run `python -m unittest -v` for the engine, command-line and actual HTTP tests. The optional human-recording fixture procedure is in TEST-RESULTS.txt. Run `sha256sum -c SHA256SUMS` and `python package.py /tmp/voicebridge-rebuilt.zip` to check and reproduce the archive.

Original code: MIT. Dependencies are installed separately. [PocketSphinx 5.0.4](https://pypi.org/project/pocketsphinx/5.0.4/), [FFmpeg filters](https://ffmpeg.org/ffmpeg-filters.html) and [CMU Flite](https://github.com/festvox/flite) retain their own terms. No third-party audio, weights or binaries are copied into this release.
