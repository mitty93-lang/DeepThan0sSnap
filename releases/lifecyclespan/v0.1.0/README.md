# LifecycleSpan v0.1.0
Audit whether a saved model lifecycle ledger documents continuous, direct model availability over an entire release horizon. See exact uncovered windows, transitions between pinned active snapshots, and explicitly recorded alias or retirement periods. Unlike VersionRoute's point-in-time resolution, this tool does not follow aliases or pick replacement models.

**Catalogue:** DS-CAP-01-05, Model identifier and lifecycle mapping. Offline continuity evidence only. Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

Run with Python 3.10+:

    python lifecyclespan.py versionroute-routes.json example.json --routes-sha256 8c8afbd2af251a06d583655fd6dd3c63f15a9cc03fd50811be0d8e28464fb1ac

The bundled route input is the unchanged illustrative VersionRoute v0.1.0 fixture from the [pinned public artifact](https://github.com/mitty93-lang/DeepThan0sSnap/blob/f163eddb9199b3a09b41a394d72976c16ad68de4/releases/version-route/v0.1.0/routes.json), not a provider status snapshot. In your own ledger, scope is exact provider + deployment + model, with second-precision UTC dates and half-open periods. Supply an independently recorded digest to bind the reviewed ledger's bytes; source links are treated only as evidence labels, never visited. Overlapping entries for the selected identity are rejected. A documented alias is not evidence of direct availability and an explicit retirement is not an undocumented gap.

Exit 0 the selected horizon is covered by direct active records, 1 there are non-active/unrecorded periods, 2 invalid input or ledger digest mismatch. The example finds 32 days of active documentation and two days of gaps, with a contiguous snapshot handoff at midnight UTC on December 1. This compares declarations, not live availability. No inference, provider queries, endpoint execution or routing occurs.

Verify with python -B -m unittest -v and sha256sum -c SHA256SUMS; rebuild with python package.py ../rebuilt.zip.
