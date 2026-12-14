# ThreadSeal v0.1.0
ThreadSeal prepares a saved conversation for human review and controlled sharing. It keeps only the exchanges listed by the reviewer and verifies exact transcript, plan and generated-file digests before writing a new reading copy. The preview gives exchange numbers and hashes without displaying the text. It never sends a copy.

    python -B threadseal.py sample.json plan.json
    python -B threadseal.py sample.json plan.json --approval approval-example.json --output reading-copy.html
    python -B -m unittest -q

The example preserves exchanges one and three, omits two and displays text markup literally. For a real release, review the proposed content locally using ThreadPocket, retain the approved digests separately, then run the export. Digests prove consistency rather than the reviewer's identity or authority. Selection does not redact private text inside included messages. Export does not authorize sharing. Output must be a new HTML or TXT file. Exit 0 preview or export verified, 2 malformed, changed or improperly approved input. Python 3.10+; rebuild using python -B package.py rebuilt.zip.

Catalogue **DS-CAP-02-01 — Consumer chat across web and mobile**, downstream of [ThreadPocket](https://github.com/mitty93-lang/DeepThan0sSnap/tree/0525750c268875d7a42cc66098e3deb4bd9f0d9f/releases/threadpocket/v0.1.0). MIT, Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
