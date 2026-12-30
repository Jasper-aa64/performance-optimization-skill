# PerfHone 0.1 implementation boundaries

## Documented procedures

- [Search and recovery](references/continuous-line.md) cover Beam, a single
  chain and atomic two-step work under a fixed budget.
- [Decision rules](references/decision-rule.md) cover pairing, independent
  confirmation, risk-based checks, guard sizing and source versus build gains.
- [Evidence](references/evidence.md) and [chart rules](references/convergence.md)
  distinguish content, measurement, layout and attribution.

## Included scripts

- [line_state.py](scripts/line_state.py) stores snapshots, appends and queries
  ledger records and formats verdicts. The two files are separate writes.
- [decision_check.py](scripts/decision_check.py) checks branch transitions,
  ancestry, two-step combinations and stale records. It summarizes attempts,
  checks digests, groups identical artifacts and classifies supplied noise,
  event counts and mutation results.
- [render_convergence_chart.py](scripts/render_convergence_chart.py) draws
  supplied points. [Windows utilities](references/windows-machine.md) provide
  optional ETW collection and known-work controls.

## Project runner responsibilities

The runner owns execution, builds, deployment, rollback, resource leases,
single-writer recovery, retries, accounting and authorization. It implements
workloads, manifests, oracles, test tools, profiler collection, ranking,
Duet synchronization, traffic assignment, any TUNA-style feedback, PGO and
layout tooling. It validates real evidence and makes statistical decisions.

## Limits

No automatic scheduler, pruning inference or host monitor is included.
Proxy quality, measurement sensitivity and coverage need local validation.
Fixed samples alone cannot eliminate systematic bias or guarantee line-wide
error control. Identical hashes collapse content only. Full-chain attribution
and claims across layouts require their own measurement designs.
