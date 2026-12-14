# TensorManifest v0.1.0

TensorManifest checks that a local SafeTensors checkpoint is structurally ready to hand off. It checks whether declared shapes agree with byte ranges, whether each shard's data is accounted for, and whether the optional index lists the actual tensors in the right files. Use it to inspect a download, compare sharded exports or record inventory evidence before loading weights.

```sh
python3 fixture.py demo
python3 tensormanifest.py demo --index demo/index.json --hash
```

The demonstration creates small original binary examples, not model weights. It reports three tensors and ten payload bytes across two shards. With an index, only named root-level shards are inspected; without one, all root-level files ending in `.safetensors` are inspected. Provide a trusted local directory. The tool understands the listed whole-byte data types in `WIDTH` and rejects unsupported formats instead of estimating lengths. It caps each header at 16 MiB, the shard count at 256, and the checkpoint tensor count at 200,000. Any supplied `metadata.total_size` is interpreted as total tensor payload bytes.

Without `--hash`, tensor payloads are not read. With it, bytes are streamed for SHA-256 without interpreting tensor values. Exit 0 means checks passed, 1 means the index and observed tensors disagree, and 2 means the files or headers are invalid or unsupported. The report is structural evidence, not a license, signing, load-compatibility or numerical-quality verdict. TensorManifest does not load a model, run runtime code, connect to providers, or unpack archives.

This release extends DS-CAP-01-04, Open-weight model distribution. See the [official SafeTensors format reference](https://github.com/safetensors/safetensors#format). Original source: MIT. Verify with `sha256sum -c SHA256SUMS` and `python3 -B -m unittest -v`; build a matching source ZIP using `python3 package.py ../rebuilt.zip`.

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
