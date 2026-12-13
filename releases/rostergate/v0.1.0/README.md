# RosterGate v0.1.0

## About

RosterGate turns a local team plan and approval ledger into a clear queue of scheduled work. Coordinators can see who owns each recurring item, which items are ready for a person to start, what prerequisites are missing, and which approvals have expired or no longer match the plan. It assigns no privileges, runs no actions, and sends no messages. This release covers the scheduling, team and approval slice of **DS-CAP-04-04 Experimental scheduling, teams, voice and approval**.

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. Original MIT-licensed implementation. Requires Python 3.10+ with no additional dependency.

## Quick start

```sh
python rostergate.py example-plan.json example-state.json --as-of 2026-12-13T13:20:00Z
python -m unittest -v
```

The example returns four occurrences: the first collection is completed, the dependent first review is ready, and the two later occurrences are scheduled. Supply your own plan and state files in the provided JSON format. All timestamps are UTC with seconds and a trailing Z.

A plan declares teams, disjoint operator/reviewer roles, named task assignments, bounded interval schedules and same-occurrence prerequisites. It rejects cyclic prerequisites and plans where an occurrence would come due before its prerequisite. The queue includes a fingerprint for each task's plan and current reviewer roster. Use this digest when recording one approval per task occurrence; record an independent reviewer, grant timestamp and expiry. Plan edits invalidate stale approvals. A completion needs an approved, due occurrence, the assigned operator, and earlier prerequisite completions. The input state is an operator-controlled record, not authenticated identity or proof that an action happened. This is a read-only planning and review tool, not a daemon, a voice interface, an identity service, or an autonomous executor.

Related behavior: [DeepSeek Harness experimental features](https://www.deepseek.com/harness/en/). RosterGate is an independent local implementation; it does not install or call the Harness.
