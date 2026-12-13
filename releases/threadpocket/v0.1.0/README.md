# ThreadPocket v0.1.0

ThreadPocket turns a saved conversation into a portable reading copy. It preserves who said what and keeps line breaks, while letting you omit entire exchanges before sharing. Open the generated HTML as a local file on desktop or mobile. Choose plain text for an editor or archive.

```sh
python3 threadpocket.py example.json --title "Exhibit reading copy" --omit 2 > reading-copy.html
python3 threadpocket.py example.json --format text > reading-copy.txt
```

Provide a local UTF-8 JSON array alternating `{"role":"user","content":"…"}` and `{"role":"assistant","content":"…"}`, the message shape used in ThreadHarbor’s browser history. The utility does not open browser storage: provide a copy you are authorized to read. Limits are 1,000 complete exchanges and 2 MiB. Repeat `--omit` to exclude multiple original, one-based exchange numbers or inclusive ranges such as `2-4`. Other exchanges keep their original numbers. The tool never overwrites its input; redirect output to a new file.

HTML includes styles but no scripts, fetched assets, network requests or active links. Message text is rendered literally, not as Markdown or HTML. The text output does not insert clickable links; a viewer may still detect plain text URLs. Omission is explicit, not automatic secret detection. Review the selected content before sharing. The conversion does not perform chat, sync browsers, access profiles or invoke models.

This release extends DS-CAP-02-01, Consumer chat across web and mobile, with offline transcript portability. The [ThreadHarbor project](https://github.com/mitty93-lang/DeepThan0sSnap/tree/main/releases/threadharbor/v0.1.0) separately implements local chat.

Verify with `sha256sum -c SHA256SUMS` and `python3 -B -m unittest -v`; rebuild with `python3 package.py ../rebuilt.zip`. MIT. Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
