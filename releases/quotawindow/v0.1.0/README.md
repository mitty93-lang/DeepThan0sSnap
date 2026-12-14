# QuotaWindow v0.1.0

Review whether proposed Microsoft Foundry Fireworks deployment allocations fit the declared pools and model whether a planned traffic sequence fits stated input-token limits. It shows where subscription allocation and deployment-level limits lead to different answers.

Run python quotawindow.py example.json or python -m unittest -q with Python 3.10+. Supply separate Global Standard and Data Zone Standard pool sizes, deployment allocations, model ceilings and declared active input tokens per minute. Then enter hypothetical requests ordered by timestamp in whole seconds. The CLI sums allocation per pool, takes the minimum of the three stated limits per deployment, and checks admitted tokens in the preceding 60 seconds. Draft rejected requests do not consume the modeled allowance. In the example one pool exceeds its declared allocation by ten and one hypothetical request exceeds the modeled window.

The [Microsoft Foundry Fireworks quota guide](https://learn.microsoft.com/en-us/azure/foundry/how-to/fireworks/fireworks-quota) distinguishes allocation from adaptive active rate and model ceiling. QuotaWindow does not simulate the provider's adaptive controls exactly, contact Azure, read real quotas, forecast 429s, change limits or send requests. Input up to 4 MiB and 20,000 hypothetical rows. Exit 0 means no modeled shortfalls, 1 emits findings, and 2 rejects malformed input.

**DS-CAP-06-02, Microsoft Foundry Fireworks route**: initial offline capacity review. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. MIT.
