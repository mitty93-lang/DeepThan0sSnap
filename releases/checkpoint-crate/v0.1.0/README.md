# CheckpointCrate v0.1.0

## About

CheckpointCrate packages a pinned open-weight model, its tokenizer, CPU runtime source and upstream license into one offline distribution ZIP. Model operators and researchers can move the bundle to a machine without internet access and verify every file before loading it. The release demonstrates the whole workflow with the small MIT-licensed stories260K reference checkpoint, not the much larger DeepSeek model.

**DS-CAP-01-04: Open-weight model distribution**  
Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

## Quick start

Use Python 3.11+. From the extracted software ZIP, fetch the four pinned inputs into a new directory. The URLs in the published manifest identify immutable source revisions.

```sh
mkdir checkpoint-input
python - <<'PY'
import json, subprocess
from pathlib import Path
manifest = json.loads(Path("pinned-files.json").read_text())
for name, f in manifest["files"].items():
    subprocess.run(["curl", "--fail", "--location", f["source"], "-o",
                    str(Path("checkpoint-input") / name)], check=True)
PY
python checkpoint_crate.py build checkpoint-input model-offline.zip
python checkpoint_crate.py verify model-offline.zip
python checkpoint_crate.py install model-offline.zip checkpoint-offline
```

On a Linux CPU machine with a C compiler, build and run the verified runtime:

```sh
cd checkpoint-offline
cc -O2 -std=c11 -D_GNU_SOURCE run.c -lm -o infer
./infer stories260K.bin -z tok512.bin -i "Once upon a time" -t 0 -n 16 -s 1
```

The reference starts “Once upon a time, there was a little girl named Lily.” This confirms that the exact checkpoint loads and runs on a CPU. It is a distribution qualification check, not a model-quality result.

## Verification and terms

The software verifies pinned sizes and SHA-256 before packing or installing. It accepts only known archive members, rejects duplicate entries and links, and never overwrites an existing destination. The manifest retains both upstream revisions and input digests. Use a trusted local parent directory. The software ZIP includes the manifest and commands; it does not contain the upstream model. The separate offline bundle you build contains all four verified files and the manifest.

Run `CHECKPOINTCRATE_ASSETS="$PWD/checkpoint-input" python -m unittest -v` to replay the package and installed runtime checks. Original software: MIT. Upstream [checkpoint](https://huggingface.co/karpathy/tinyllamas/tree/0bd21da7698eaf29a0d7de3992de8a46ef624add) and [llama2.c](https://github.com/karpathy/llama2.c/tree/350e04fe35433e6d2941dce5a1f53308f87058eb) retain their notices. The runtime build requires Linux and C11; other architectures and environments need their own verification.
