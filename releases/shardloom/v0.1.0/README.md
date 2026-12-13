# ShardLoom v0.1.0

**DS-CAP-06-08 — ModelScope checkpoint distribution**

ShardLoom helps model researchers and deployment operators stage a public ModelScope checkpoint as local data files. It previews the exact byte count, checks available space, streams each file against its reported SHA-256, validates the weight index, and records a receipt. Include the upstream LICENSE with any permitted handoff.

Use Python 3.10+. Start with a plan:

```sh
python shardloom.py deepseek-ai/DeepSeek-V4.1-Flash-1017 --revision master --plan
python shardloom.py deepseek-ai/DeepSeek-V4.1-Flash-1017 --revision master --metadata-only --output ./deepseek-metadata
python -m unittest -v
```

For a full data-only snapshot, choose a reviewed upstream revision, remove `--metadata-only`, and set `--max-bytes` above the plan's size. Use a new output directory on storage you control. Failed transfers leave no output snapshot. ModelScope's manifest provides file hashes; for repeatable rollout, keep the receipt and use a pinned upstream revision. The tool stages root-level JSON, SafeTensors, license, notices, tokenizer data, and template metadata. It never loads weights as a program or runs repository Python. Configure inference separately with a compatible serving stack.

Reference: https://www.modelscope.cn/models/deepseek-ai/DeepSeek-V4.1-Flash-1017

Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. No upstream weights, source, or license text are redistributed in this package.

## Qualification and license

Original ShardLoom source: [MIT](LICENSE). See [NOTICE](NOTICE) for attribution. The live ModelScope plan listed 48 SafeTensors shards; eight real metadata files totaling 13,864,726 bytes were downloaded and hash-verified. Full transfer, file hashes and index validation were tested using local data-only shard fixtures. The full upstream weight download and inference were not performed.
