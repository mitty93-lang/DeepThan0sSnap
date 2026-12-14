# EffortGuard v0.1.0
Check a saved batch of reasoning-budget requests before using the operator's chosen local runtime. EffortGuard verifies exact model, revision and mode, checks declared thinking and total output bounds, and makes the configured final-answer headroom visible. It does not run, configure or contact any model or provider.

**Catalogue:** DS-CAP-03-05, Thinking mode and reasoning-effort control. This increment is offline configuration preflight. Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

Run with Python 3.10+:

    python effortguard.py policy.json example.json --policy-sha256 e012c74efa4b86a73f19b01883e061b5cceebe0a2ba1b05feacc977312759a84

Use the sample files as schemas. Obtain the independently approved policy digest from the team maintaining the model policy; the SHA-256 checks exact file bytes, not the identity or accuracy of the policy author. Profiles have no fallback across model revisions or modes. The operator supplies the supported budgets and maps controls to the actual runtime. The example policy is illustrative and does not establish any model support.

Exit 0 passes all rows, 1 holds one or more for review, 2 uses invalid input or a mismatched policy digest. In the example, 72 total tokens minus 48 thinking tokens leaves the required 24 final tokens; 71 total does not. Three of four requests are held: short headroom, unknown revision, and a nonzero thinking request in the off mode that also exceeds its output cap. Budget headroom is planned arithmetic, not measured generation or a guarantee of answer quality.

Verify with python -B -m unittest -v and sha256sum -c SHA256SUMS. Rebuild with python package.py ../rebuilt.zip.
