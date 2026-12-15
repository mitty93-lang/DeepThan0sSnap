# ThreadBranch v0.1.0

Save a readable copy of one edited conversation without mixing in responses from sibling branches. ThreadBranch follows the selected node's parent links back to the root, then writes user and assistant messages in order. It never loads a model or opens attached files.

```sh
python threadbranch.py example.json
python threadbranch.py example.json --tip old-answer --format json
```

Requires Python 3.11 or newer; no extra packages. Input is one locally saved JSON conversation object with a mapping, a current_node (unless you pass --tip), and parent/message per node. For an array export, first save the desired conversation object separately. Text content consists of ordered string parts. System/tool/developer/function and empty structural nodes are not displayed. Mixed-media user/assistant nodes, missing parents and cycles fail with exit 2 and no transcript. JSON output supplies branch tip, per-message node IDs and source SHA-256. Text output is literal, not HTML; inspect it as a file if the content is untrusted. The fictional demo contains a draft and its separate edited branch.

This is an offline reader for the documented mapping shape in the sample, not a guarantee about every export version. It does not recover deleted or missing messages. Download exported data from your own account before use. Run `python -m unittest -v` and `python package.py ../ThreadBranch.zip` for verification.

Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. MIT.
