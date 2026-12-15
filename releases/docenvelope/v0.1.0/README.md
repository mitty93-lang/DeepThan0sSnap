# DocEnvelope v0.1.0

Package an explicit set of local documents for an assistant, editor or colleague. The tool preserves their exact bytes and relative locations, excludes every unlisted file, and adds a readable size and SHA-256 manifest. A separate verification command checks membership and bytes without extracting or executing anything.

```sh
python docenvelope.py create documents example.json handoff.zip
python docenvelope.py verify handoff.zip
```

Requires Python 3.11+ and an output filesystem supporting hard links. The selection is a UTF-8 JSON array of paths relative to the supplied root. The original sample includes meeting hours and orientation, excluding the nearby unlisted draft. The ZIP is not encrypted; a manifest proves internal consistency, not who approved or sent the documents. Treat any local output folder as trusted and do not modify the source while it is being read. The tool uses no network, globs or extraction, rejects aliases and path collisions, and does not overwrite existing destinations. Negative inputs produce exit 2 without a verified receipt.

Verify with `python -m unittest -v`. Rebuild the release archive with `python package.py ../DocEnvelope.zip`.

Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. MIT.
