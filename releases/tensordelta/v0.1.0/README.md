# TensorDelta v0.1.0

Compare two saved SafeTensors checkpoint snapshots before distributing updated open weights. A hash tells you that bytes changed; TensorDelta distinguishes shape additions/removals and numerical changes, then reports how many values exceeded your tolerance and where the first difference appears.

**Quick start (Python 3.11+, standard library):**

```sh
python tensordelta.py before.safetensors after.safetensors --atol .125
python tensordelta.py before.safetensors after.safetensors --atol .0625
```

The first command passes (exit 0). The second reports one value outside tolerance at row-major index 3 (exit 1). Invalid or unsupported input exits 2 without a JSON report. Reported differences use `math.isclose` and each input's SHA-256. Cross-dtype matching compares decoded values. A pass covers numerical similarity and shape equality, not identical serialization, metadata or dtype. The implementation reads local F32/F64 SafeTensors only (64 MiB and 1 MiB header per file), refuses gaps/overlaps and nonfinite values in compared tensors, and does not retrieve or output weights, run models or call providers. Use original or authorized local files.

The two demo files are original designed educational tensors, not downloaded weights. Regenerate them with `python make_example.py`. Format reference: [Hugging Face SafeTensors format](https://github.com/huggingface/safetensors#format). Use `python -m unittest -v` and `python package.py ../tensor-delta.zip` for qualification and rebuild.

Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. MIT.
