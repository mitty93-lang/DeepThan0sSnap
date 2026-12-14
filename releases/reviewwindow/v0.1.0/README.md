# ReviewWindow v0.1.0

ReviewWindow proposes the highest-priority set of review appointments that fit the times reviewers say they are available. Use it to compare candidate document or release review slots before anyone books them. It lists appointments that did not fit and which selected times they conflict with.

`python3 reviewwindow.py example.json`

The example selects two back-to-back reviews worth 10 points instead of one overlapping review worth 7. Enter each candidate once with an assigned reviewer, fixed start and end, and a nonnegative priority you choose. Supply availability for each reviewer. Timestamps are explicit UTC to the second. Intervals are start-inclusive and end-exclusive, so an appointment ending at 11:00 does not overlap one starting at 11:00. Adjacent availability blocks combine.

The program optimizes each reviewer independently. It first maximizes total priority, then the number of appointments, then chooses the earliest lexical sequence of appointment IDs in chronological order. It never assigns another reviewer, moves an appointment, opens a calendar, checks authorization or sends messages. Shared resources and multi-reviewer meetings are outside the input model. An omitted appointment is not a rejected approval.

This release advances the offline scheduling portion of DS-CAP-04-04, Experimental scheduling, teams, voice and approval. [RosterGate](https://github.com/mitty93-lang/DeepThan0sSnap/tree/main/releases/rostergate/v0.1.0) separately tracks plan-bound approvals. Verify `sha256sum -c SHA256SUMS` and `python3 -B -m unittest -v`; rebuild with `python3 package.py ../rebuilt.zip`.

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. MIT.
