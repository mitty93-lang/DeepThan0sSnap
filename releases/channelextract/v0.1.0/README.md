# ChannelExtract v0.1.0

Take the selected speaker channel from a local stereo PCM WAV and save it as a mono WAV without mixing or resampling. The tool never detects or labels speakers; use it when the recorder placed a known microphone on each input channel.

```sh
python channelextract.py channels.wav right.wav --channel right --input-sha256 "$(cat fixture-pin.txt)"
```

Python 3.11+ standard library. Use a destination filesystem supporting hard links. Signed PCM widths of 16, 24 and 32 bits and 8-bit unsigned PCM are copied byte-for-byte at 8–192 kHz. Source hash is required; output reports exact counts, rate and both container and PCM hashes. No input metadata is retained in the new mono container. Refuses an existing destination, changed input, malformed WAV or an already-mono source, without publishing an output. A WAV saved as mono does not remove background sounds present on that selected microphone. No live transcription, uploads or execution of attachments.

Run `python -m unittest -v` and rebuild with `python package.py ../ChannelExtract.zip`. The small original 24-bit fixture was generated independently of the converter, including minimum and maximum sample values.

Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. MIT.
