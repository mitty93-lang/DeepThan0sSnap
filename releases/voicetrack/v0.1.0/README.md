# VoiceTrack v0.1.0: Offline timed narration

DS-CAP-05-05 Speech-to-text and text-to-speech APIs. Turn a local English cue sheet into one mono 16 kHz WAV with each synthesized line placed at its exact requested starting frame and silent gaps between windows. Unlike VoiceBridge's one source-to-WAV action, VoiceTrack composes multiple speech clips on one timeline without shortening an overrunning line or overwriting the destination. Run `python voicetrack.py cues.json narration.wav` on Linux with FFmpeg built with the Flite filter; see https://ffmpeg.org/ffmpeg-filters.html#flite . Uses Flite's installed SLT voice and does not redistribute its library, assets or weights. Input examples are original fictional announcements. The timings and signal were verified; no voice-quality or intelligibility score is claimed.

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

## Verify and recover one cue

Save the JSON composition receipt by redirecting the synthesizer output, then use a zero-based cue number:

    python voicetrack.py cues.json narration.wav > composition.json
    python recover.py narration.wav composition.json 0 first-cue.wav

Recovery checks both the entire PCM digest and selected cue digest before creating an output file. It does not recompress or alter the speech samples and will not overwrite an existing file. Optional evaluation uses PocketSphinx 5.0.4, BSD-licensed, from https://github.com/cmusphinx/pocketsphinx . No evaluator model or output speech is redistributed in this archive. The recorded word error count is an unprompted machine observation on these two synthetic cues, not a human listening test or a general intelligibility claim.

## Separate eight-cue acceptance suite

Run `python qualify_voice.py independent-cues.json` with the optional local evaluator installed. The eight original prompts were frozen before evaluation. The verifier checks exact start and end frames, every recovered sample hash, invalid cue metadata, cue limit, overlapping windows, overrun, tamper, unknown cue, and destination overwrite. See independent-results.json for exact unprompted recognition and errors, and prior-replay.json for the first two cues. Neither the voice assets nor the evaluator weights are included.

VoiceTrack uses the installed SLT voice with the FFmpeg Flite filter. The selected voice is recorded in the receipt. The separately frozen paired-cue study reports both voices with the same unprompted PocketSphinx evaluator and identical text. This compares two installed voices on this sample and does not establish a general listening-quality ranking. No voice or evaluator assets are redistributed.

The retained paired evidence predates this SLT-only package: on six separately frozen lines, the unprompted evaluator recorded 5 edits on 40 SLT reference words and 31 edits on 40 KAL reference words. KAL is not supported by this release. Three sets of original announcements exercise 16 SLT cues with exact timing and independently checked PCM recovery. The transcript observations describe this automated evaluator only. No human ratings or speech-to-text product are included.
