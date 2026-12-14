# ApprovalForecast v0.1.0
ApprovalForecast checks a saved team plan before a coordinator commits to a handoff. It validates the exact plan/state digests, runs RosterGate's approval and dependency checks, and reports whether each saved approval spans the whole declared work window. Future dates and missing prerequisites are not treated as completed actions.

    python -B approvalforecast.py policy.json example-plan.json example-state.json
    python -B -m unittest -q

The original RosterGate example has one completed occurrence. Its first review's active approval ends at 14:00 UTC, five minutes before the illustrative 45-minute work window would end; later tasks still lack approvals. Start is the later of due time and the recorded observation time. Windows are half-open; an approval expiring exactly at the finish covers that interval. The horizon controls which due times to include, not how long work may last. Save the durations and pins independently. A passed row says only that the existing declaration covers the proposed window; it does not grant authority, predict future dependency finishes, book a slot, run a task, or send anybody a message. Exit 0 no reported holds, 1 holds, 2 invalid evidence.

Catalogue **DS-CAP-04-04 — Experimental scheduling, teams, voice and approval**, builds on unchanged [RosterGate](https://github.com/mitty93-lang/DeepThan0sSnap/tree/0c135f916e02f6059d46d8b59becb062f12638df/releases/rostergate/v0.1.0). Python 3.10+, byte-identical rebuild with python -B package.py rebuilt.zip. MIT; Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
