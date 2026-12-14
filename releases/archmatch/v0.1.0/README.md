# ArchMatch v0.1.0

Compare an existing model's local configuration with a scoped list of native SGLang architecture evidence. The report shows the named source entry for each match and flags when the local configuration declares additional code mappings or quantization. No model is downloaded, imported, served or modified.

```sh
python archmatch.py example.json evidence.json
python -m unittest -q
```

Python 3.10+, no dependencies. Input is a model's local UTF-8 JSON `config.json` with `architectures`, plus an evidence JSON containing the exact SGLang release tag and module-to-class entries. Each file is limited to 1 MiB. The example checks two declared architectures: Qwen2 matches the stated native source; the other has no entry. Output records digests of both inputs. Exit 0 means one or more native evidence entries match; exit 1 means none match supplied evidence; exit 2 means invalid input. Multiple matches are reported without selecting a runtime backend.

The small, maintained example covers the upstream v0.5.9 [Llama module](https://github.com/sgl-project/sglang/blob/v0.5.9/python/sglang/srt/models/llama.py#L757-L762) and [Qwen2 module](https://github.com/sgl-project/sglang/blob/v0.5.9/python/sglang/srt/models/qwen2.py#L614). It records class names and links, not copied implementation code. Refresh evidence against the installed release. Match status is metadata evidence, not a guarantee that weights, runtime build, quantization, accelerator, adapters or custom code work, and no match does not prove unsupported. The report is offline and does not authenticate a user-edited evidence table or open its links.

**DS-CAP-07-03, SGLang serving compatibility status**: initial static architecture evidence matching. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. MIT.
