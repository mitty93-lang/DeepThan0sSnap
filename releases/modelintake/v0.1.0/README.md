# ModelIntake v0.1.0
ModelIntake gives teams a reproducible intake check for an open-weight checkpoint transferred between people or storage locations. It combines TensorManifest's structural checks with ArchMatch's static SGLang evidence and adds a digest lock covering the config, index, all weight shards and the architecture evidence file. Run it before handoff and again on receipt to catch broken index mappings, extra or changed shards and architecture declarations that need a separate review. It never downloads, loads or executes a model.

**DS-CAP-01-04: Open-weight model distribution**, checkpoint transfer and intake. Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. MIT original software.

## Quick start
With Python 3.11+ run:
~~~text
python example_setup.py sample
python modelintake.py preflight sample architecture.json
python modelintake.py lock sample architecture.json > approved.json
python modelintake.py verify sample architecture.json --expected-lock approved.json
~~~
The sample uses a generated two-shard structural fixture, not trained weights; verified result is three tensors and ten payload bytes, no byte drift. A one-byte payload change keeps the structure valid but fails lock comparison, as verified by the regression test.

Use a stable, trusted local directory containing config.json, index.json and exactly the portable SafeTensors files named in the index. Provide a separately reviewed native-architecture evidence JSON. The checksum lock comes from the approved origin and guard it separately from the transfer; it is not a signature. Code mapping and quantization require review. Native metadata presence does not establish operational runtime qualification. Exit 1 means review or digest drift, 2 invalid inputs. No remote fetches, inference, arbitrary code, or archive extraction.

Primary references: [SafeTensors data format](https://github.com/safetensors/safetensors#format), [SGLang pinned Qwen2 declaration](https://github.com/sgl-project/sglang/blob/v0.5.9/python/sglang/srt/models/qwen2.py). Both existing local tools and generated fixture source are included with original MIT attribution; no upstream software or weights are redistributed.
