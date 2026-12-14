# UsageFence v0.1.0

Before using consumer-service data for model improvement, compare the candidate manifest with a reviewed eligibility snapshot. UsageFence flags absent eligibility, changed content or subjects, duplicate records, and exact content or subject overlap across training, validation and test splits. It never reads training text or starts a training job.

Run python usagefence.py eligibility.json candidate.json --eligibility-sha256 "$(cat ELIGIBILITY-PIN.txt)" and python -m unittest -q with Python 3.10+. The sample includes four candidate rows and demonstrates both split overlaps and a record no longer authorized by the supplied snapshot. Real operators must obtain the expected eligibility digest independently. Inputs carry only opaque IDs, declared split names and SHA-256 content identities. The report prints row locations and findings without raw IDs or record digests.

This is a downstream check complementary to ConsentLane's event replay. Freshness, completeness and validity of consent must come from the reviewed source. It finds exact prohibited combinations in the declared records, not fuzzy duplicates. Exit 0 means no scoped findings, exit 1 reports findings, and exit 2 rejects malformed or unpinned inputs. Limits: 8 MiB each, 50,000 eligible records and 20,000 candidates.

**DS-CAP-08-03, Consumer-service data collection and model-improvement use**: additional offline candidate manifest review. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. MIT.
