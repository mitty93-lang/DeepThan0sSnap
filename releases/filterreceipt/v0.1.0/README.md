# FilterReceipt v0.1.0

Check saved Microsoft Foundry non-streaming chat responses for content-filter outcomes without exposing text. The report separates an HTTP 400 content-filter prompt block, a filtered completion, missing or unavailable evidence, and other service errors. This helps teams test their application handling of incomplete results.

Run python filterreceipt.py example.json and python -m unittest -q with Python 3.10+, no dependencies. Supply a JSON object with the captured HTTP status and original response body; the example is inert editorial test metadata, not an actual affected response. The tool reports recognized category and severity annotations but does not echo prompt, completion, or free-form error text. It includes the exact capture's SHA-256.

The [Microsoft Foundry filtering documentation](https://learn.microsoft.com/en-us/azure/ai-foundry/foundry-models/concepts/content-filter?view=foundry-classic) describes prompt errors, filtered finish states and annotation errors. Exit 0 means complete recognized filter metadata reports no block. It does not establish that text is safe. Exit 1 reports a block, interruption, incomplete annotations or service issue. Exit 2 returns no report for unsupported or malformed input. Supports 2 MiB, up to 32 ordered choices; streaming responses are outside scope. It does not connect to the provider, handle credentials, modify policy or run a deployment.

**DS-CAP-06-01, Microsoft Foundry Direct from Azure**: initial offline filter response handling. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. MIT.
