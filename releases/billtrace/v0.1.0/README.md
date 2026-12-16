# BillTrace v0.1.0

**DS-CAP-08-01: Token, cache and time-of-day pricing.** BillTrace reconciles saved USD token invoice lines against original metered events and a declared tariff book. It links every billed line to named event IDs, calculates costs in exact integer units using the existing MIT TokenMeter, and applies half-up rounding only after summing each line. Reports show missing allocations and signed discrepancies. Unknown, duplicate, mixed-currency or unsupported rounding requests are rejected without output. This is a read-only operator tool, not a billing integration, payment action or tax/credit calculator.

    node billtrace.cjs tariffs.json events.json invoice.json
    node qualify.cjs

Use Node.js 20+ with ICU. The sample uses original fictional events and invoice amounts and the published numerical Flash rates in [DeepSeek Models & Pricing](https://api-docs.deepseek.com/quick_start/pricing/). The dates are illustrative, not claims that the provider kept these rates throughout the scenario window. Day/time treatment uses declared UTC intervals, held unchanged in the test. Two peak events sum to $0.00864 before rounding to $0.01; the off-peak event rounds to $0.00. Rounding each peak event separately would falsely produce $0.00. Exit 0 means matched; exit 1 requires review; exit 2 means the input contract failed. All three input hashes accompany the report. Original MIT software and its MIT TokenMeter component credited to Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
