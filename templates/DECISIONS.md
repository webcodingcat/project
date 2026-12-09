# DECISIONS

Every decision and assumption that holds, whether the client took it or
the team. Newest entries first. Facts about the world are no decisions:
they stand in EXPERIMENTS.md with their evidence.

Format:

## <date> <short title>

- Type: decision | assumption | change | approval
- By: client | team
- Where: problem | design | elaboration | check | delivery | build <phase> | clarification
- What: <one sentence>
- Why: <one sentence; for the client's decisions in their words, never
  invented>
- Rejected: <alternatives and why not, one line; only where there were any>
- Cost of change: low | medium | high
- Q: <Q<n>, if it answers a question>
- Replaces: <date> <title of the earlier entry>   (only if it replaces one)

The client decides what lands on them: behaviour they or their users
notice, cost or operation, data of people or the law, lock-in that makes
a later wish expensive. The team decides the rest and records it here with
the cost of a later change.

An entry that revokes or changes an earlier one states in full what holds
now, names the earlier entry under `Replaces:`, and the earlier entry is
deleted, so this file holds only what is valid.

Keep entries short and their titles telling: agents find the entries they
need by their titles and do not read this file in full. Details belong in
ARCHITECTURE.md or the plan.
