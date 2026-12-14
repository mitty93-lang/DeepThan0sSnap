# ShardAudit v0.1.0
ShardAudit lets a model custodian re-check an existing locally staged ShardLoom data folder before handing it to someone else. It verifies exact file sizes and SHA-256 digests against a separately pinned transfer receipt, calls out extra, missing, modified or nonregular entries, and checks that a declared checkpoint index maps to all and only the verified shard files. It never loads or contacts a model or provider.

    python -B example_setup.py demo
    python -B shardaudit.py demo demo/.shardloom-receipt.json --receipt-sha256 PIN_FROM_SETUP
    python -B -m unittest -q

The generated fixture uses original inert bytes and is not a compatible model. Replace PIN_FROM_SETUP with the printed digest. On real handoff, obtain this digest independently from the approved exact transfer record. Use a stable trusted directory, not a writable hostile or concurrent source, and an explicit scan byte cap suitable to your storage. The report separates metadata-only, checkpoint without declared index, and validated index mapping. It checks saved metadata and assignment names, not tensor contents, provider authenticity, model operation, requirements or redistribution rights. Exit 0 scan matches declared evidence, 1 issues present, 2 invalid/unsupported receipt. Python 3.10+; reproduce using python -B package.py rebuilt.zip.

Catalogue **DS-CAP-06-08 — ModelScope checkpoint distribution**. Consumes the published [ShardLoom](https://github.com/mitty93-lang/DeepThan0sSnap/tree/12120185d869fbb0b059bb3486f1342b12f02355/releases/shardloom/v0.1.0) receipt shape without bundling a model. Original MIT source; Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
