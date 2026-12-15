# MessageTape v0.1.0

Translate a saved text-only Chat Completions request to a Messages request, or convert it back. MessageTape retains the exact system and turn text (including whitespace and Unicode), checks the round-trip mapping, and requires you to name the destination model explicitly. It does not send any request or claim the two models respond equivalently.

```sh
python messagetape.py chat example-chat.json --target-model sample-messages > messages.json
python messagetape.py messages messages.json --target-model sample-chat > restored.json
python messagetape.py chat example-chat.json --target-model sample-messages --receipt-only
```

Python 3.11+ standard library. Supported controls: model, max_tokens, messages, and the Messages system string. Supported turns are alternating user/assistant strings ending in a user message. System text may appear once, first, in Chat; it becomes the top-level Messages system string. The numerical token limit is copied as declared, not recalculated for another tokenizer. Tools, sampling options, media blocks, other controls and invalid turn order are rejected without partial output. The receipt contains no message text, but digests are not anonymization or signatures. The original fixture is fictional and never sent to any provider.

Verify with `python -m unittest -v` and rebuild with `python package.py ../MessageTape.zip`.

Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. MIT.
