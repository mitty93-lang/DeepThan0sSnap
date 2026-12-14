# JobBudget v0.1.0
JobBudget helps a reviewer find jobs that waited or ran longer than the team's chosen limit using a saved Hugging Face Jobs export. It verifies the capture against a separately recorded SHA-256, distinguishes measured time from how long an active job had been observed, and flags missing timestamps rather than filling them in. No services or command payloads are contacted or displayed.

    python -B jobbudget.py capture.json plan.json
    python -B -m unittest -q

The example represents four fictitious jobs. One completed after a 2-second queue and 8-second run; one active run crossed 9 seconds; another has no start timestamp; one scheduled row has no applicable runtime. The as-of timestamp must be the recorded observation time, never a later reconstruction unless marked separately by the operator. Rows with inconsistent evidence are held. Limits are integer milliseconds and comparisons use integer microseconds. An ongoing elapsed value is not a completion time or invoice. Job keys use digest pseudonyms, not anonymity for guessable IDs. Nothing polls, starts, cancels, provisions or authenticates. Exit 0 no rows held, 1 a report contains holds, 2 invalid evidence. Python 3.10+; reproduce with python -B package.py rebuilt.zip.

Catalogue **DS-CAP-06-07 — Hugging Face model distribution and managed jobs**. Includes unchanged [JobTrace](https://github.com/mitty93-lang/DeepThan0sSnap/tree/861b0cea5d45509e85ae6ed1b295cb74a8a726de/releases/jobtrace/v0.1.0). MIT, Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
