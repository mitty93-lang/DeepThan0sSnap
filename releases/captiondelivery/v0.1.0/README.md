# CaptionDelivery v0.1.0
CaptionDelivery checks a saved CaptionAssembly audio-and-caption pair before an accessibility or production handoff. It verifies both files against a separately pinned receipt, reads real WAV frame counts, and flags overlapping cues, cues extending past audio, short cues, and dense or long caption lines. The report does not repeat caption text.

```sh
python -B example_setup.py demo
python -B captiondelivery.py demo/audio.wav demo/captions.vtt demo/receipt.json demo/policy.json
python -B -m unittest -q
```

The example generates an analytic two-second PCM clip for an exact timing check; the second cue runs past the audio and exceeds the configured reading-rate and line-length limits. For a real delivery, use the actual output from CaptionAssembly and keep the reviewed receipt SHA-256 independently. This tool accepts the plain WebVTT shape from CueForge, not arbitrary markup or subtitle formats. Character limits are Unicode code points after decoding entities, not display widths. A passed report verifies bytes and declared editorial rules, not spoken-word accuracy, audio quality or accessibility compliance. Exit 0 passes, 1 report requires review, 2 invalid input or changed evidence. Python 3.10+; `python -B package.py rebuilt.zip` reproduces the ZIP.

Catalogue **DS-CAP-05-05 — Speech-to-text and text-to-speech APIs**, extends the saved output of [CaptionAssembly](https://github.com/mitty93-lang/DeepThan0sSnap/tree/b90da239f5a8b8e893969eae59f8152e4f44ffd6/releases/captionassembly/v0.1.0). MIT, Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
