# PanelQuilt v0.1.0

## About

PanelQuilt is a small plugin harness for desktop users and developers who want reusable document actions without installing executable extensions. A manifest defines the menu, action labels, and which task words suggest each built-in. Review the manifest before installing it. Then plan and approve one action over a pasted or redirected text document. The source is open so users can check exactly what each action can do.

**Catalogue DS-CAP-04-01: Plugin-based agent harness**  
Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

## Quick start

Use Python 3.10+ and a POSIX shell from the extracted ZIP. No account or Python packages needed.

```sh
python harness.py review example-plugin.json
```

Inspect the displayed action labels, built-ins, and result limits. Copy its `review_sha256` value into the install command:

```sh
python harness.py install example-plugin.json reviewed.json --confirm REVIEW_SHA256
python harness.py plan reviewed.json 'outline headings' < example-document.md
```

Inspect the selected action and document fingerprint. Copy the displayed `approval_sha256`, then run:

```sh
python harness.py run reviewed.json 'outline headings' --confirm APPROVAL_SHA256 < example-document.md
```

The example returns **Community garden** and **Next workshop**, skipping the heading-like line inside the fenced example. Substitute your own UTF-8 document through standard input. Keep the task text and document bytes unchanged between plan and run.

## Create and review an extension

Use `example-plugin.json` as a template. Give each action an ID, one allowed built-in (`count`, `outline`, `terms`), a visible label, between 1 and 12 distinct ASCII task words, and a limit of 1–100 for outline or term results. Opening syntax is strictly validated and unknown fields are rejected. The app generates an action plan using a deterministic local word matcher, not a downloaded model or model service. Unmatched or tied tasks require explicit selection with `--action ID`. Only an installed action can be selected. A plan selects one action; it does not execute a chain.

The installation receipt is a local file pinned to the reviewed manifest's canonical hash. Installation never overwrites an existing receipt. A run separately confirms the receipt, selected action, task, and exact input bytes. The hashes detect mismatches and do not authenticate a party with control over your local files. Keep receipts in a directory you control.

Manifests are limited to 32 KiB; documents to 256 KiB. The plugin layer cannot open files, make network calls, execute commands, create additional permissions or run code from a document. The CLI reads only the manifest and receipt paths you select, and the document on stdin. All output is JSON. A text interface presents panels and preview as structured fields; it is not a graphical plugin host.

## Verification and rights

Run `python -m unittest -v`. The test suite includes a real CLI installation through execution, repeated install refusal, receipt manipulation, byte-bound approval, and unsupported/ambiguous actions. The example is an original, inert document. Project source: MIT. The [provider's plugin-harness repository](https://github.com/deepseek-ai/deepseek-harness) informed the functional category; its plugins, assets, and code are not bundled.
