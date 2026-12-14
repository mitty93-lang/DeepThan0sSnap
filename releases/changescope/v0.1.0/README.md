# ChangeScope v0.1.0
ChangeScope helps a maintainer review what changed between two saved Python source trees and which tests should be considered. It runs the existing ImportLayers parser over both snapshots, tracks added, removed or changed files by digest, and walks the reverse import graph from both sides of each change. Removing a module does not erase evidence of modules that used to depend on it. New static cycles or affected current modules with no mapped tests put the review on hold.

```sh
python -B example_setup.py demo
python -B changescope.py demo/plan.json demo/before demo/after
python -B -m unittest -q
```

The example changes a reading module and reaches its dashboard and consumer. It also removes a module and associates its former dependent with the review. Declare the modules for each exact tree and the test IDs that humans have mapped to them; test IDs are labels, never commands. Digest differences include comment and formatting changes. Static coverage applies only to declared explicit imports that ImportLayers can resolve, not dynamic imports or actually executed behavior. The report never imports supplied Python files, starts tests on behalf of a user, or rewrites branches. Exit 0 static review ready, 1 new cycle or unmapped current module, 2 invalid input. Python 3.10+; `python -B package.py rebuilt.zip` reproduces the archive.

Catalogue **DS-CAP-01-01 — Reasoning, coding and agent tasks**. Includes unchanged [ImportLayers](https://github.com/mitty93-lang/DeepThan0sSnap/tree/0329ef70dd339d3bae5af083f502aaaf418457d7/releases/importlayers/v0.1.0). MIT; Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
