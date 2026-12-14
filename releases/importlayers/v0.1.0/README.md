# ImportLayers v0.1.0

Understand how selected Python modules depend on each other before reviewing a change. ImportLayers reads Python syntax as data, maps local imports, and lists dependency-first layers, cycles and modules waiting on cycles. It does not import or execute sources and does not analyze vulnerabilities.

Run python importlayers.py example.json demo and python -m unittest -q with Python 3.10+. Name up to 128 local dotted modules in the manifest with true for a package initializer and false for a module file. The CLI resolves those names to paths under the supplied local root. It reads UTF-8 files up to 256 KiB, rejects direct symlink path components, records source digests, and considers only declared modules. In the sample, readings comes before dashboard.

This is a static approximation of explicit imports. It includes explicit imports inside functions or conditions and resolves relative declarations with the supplied package hierarchy. It does not simulate Python's importer, namespace packages, dynamic imports or wildcard side effects; it does not infer runtime blockers. Exit 0 means no static cycles, 1 reports cycles, and 2 means malformed/unsupported input. Inspect a trusted, fixed tree rather than a directory shared with concurrent untrusted writers.

**DS-CAP-01-01, Reasoning, coding and agent tasks**: initial offline human-led coding analysis. No automation or autonomous code execution. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. MIT.
