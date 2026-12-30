# Continuous line

A continuous line promotes each confirmed and verified candidate to the
baseline for the next hypothesis. The [core rules](../SKILL.md) apply throughout.

## Opening authorization

Sign a separate contract before the first run. Keep it immutable and
reference it by path from `state.json`. Record the following.

- Record versions of the skill, evaluator, runner and actual dependencies.
  Freeze exports for audits. Include generation authorization and provenance.
- Set total budget, units, patch and hypothesis caps, search slots and depth,
  per-stage limits including retries, and reserve the final comparison.
- Name allowed changes, timing boundary, workload, host set, pairing method
  and resource isolation. Freeze build B0 in Phase A and logic S1 in
  [Phase B](decision-rule.md#build-and-layout-optimization).
- Declare the screening rule, [all targets or a feature-specific subset](decision-rule.md#workload-targets-and-guards),
  guard tolerances for the remaining cells and other metrics, and the
  [confirmation plan](decision-rule.md#fast-and-fine-resolution), including
  any deterministic tier selection and calibration rule. If subsets vary by
  hypothesis, freeze the selection criteria at opening and record each subset
  and its rationale before screening.
- Specify the [change-triggered checks](decision-rule.md#which-check-runs-when),
  the final comparison and its sample size.
- Stop on budget exhaustion, N consecutive hypotheses without a landing, or
  the landed version within an agreed distance of the larger floor
  ([two floors](floors.md)), whichever comes first. Only enable a floor stop when the
  design keeps layout, bytes touched and cores fixed and the probe assumptions
  hold on the current version. Otherwise use budget and N alone.
  Variants screened together count once toward N. Specify whether the cap
  counts hypotheses or patches.

At opening, estimate the share of the candidate budget consumed at N and
at the cap, both for screen-only misses and for the expected mix of screens
and confirmations. On an already optimized baseline, size both counts to
allow several distinct approaches even when local edits fail cheaply.
If gains approach [layout variation](decision-rule.md#code-layout-variation),
use the remaining attempts for data structure or algorithm changes, or opt
into Paper/Audit for layout testing. Keep counting every valid miss.

The signed contract overrides the default stop rules here and in `SKILL.md` when
it names each difference before the first candidate. A difference it does not
name leaves the default in force.

A later change from the user is appended to the contract as an amendment with
its date and source and applies only to candidates opened after it; it never
relabels earlier results.

## Search strategy

| Situation | Start here |
|---|---|
| Multiple algorithms or representations, useful cheap proxy | Beam with two or three slots as a starting point. Extend through rounds while the proxy predicts full measurements. |
| One resource with expensive confirmation | Screen branches serially if cheap. Otherwise follow one chain. |
| Multiple isolated leases | Explore concurrently within the same caps and budget. Serialize baseline promotion. |
| Weak proxy, tiny gains or layout spread dominates | Narrow to one chain, switch to authorized build work or stop at the declared resolution. |
| Benefit depends on preparatory work | Use [two steps](#two-step-candidates) within one hypothesis. |

Freeze switching criteria before search, including proxy calibration, maximum
rounds and when the next screen plus confirmation would invade the reserve.
All paths consume the same ledger budget. Slot counts are tunable. There is
no universal percentage cutoff. Pruning by rank is separate from a valid miss.

## Branch pool

Start each branch from the current landing. Record candidate and branch IDs,
exploration parent IDs, landed baseline ID, depth, hypothesis, proxy, cost,
checks and artifact references. A child may build on an unlanded parent.
Local parent deltas rank experiments only. Screen the entire diff against
the current landing. Retain diverse directions under the frozen ranking rule.

A rank cut releases a slot. A pruned record on the current base can still
supply ideas to a new proposal without reopening the old candidate.
A fusion records all contributing parents and starts with a unique candidate
ID. Repeat checks and screening. Never inherit confirmation. Select one winner
under the rule and use [independent data](decision-rule.md#selection-and-confirmation).
Advance only after verification. A landing invalidates every outstanding
measurement tied to an older base. Retain historical verdicts in the ledger.
Reapply promising ideas with new IDs and fresh screens or drop them.

[decision_check.py](../scripts/decision_check.py) validates runner-supplied
records. Register parents before children. A candidate progresses through
`PROPOSED → CHECKED → SCREENED → SELECTED → CONFIRMED → VERIFIED → LANDED`.
A valid failure ends in `REJECTED`. Rank cuts are `PRUNED`, superseded work
is `STALE` and infrastructure failures leave work `PAUSED`. Resume only
at the prior stage. `PENDING_PREP` can only contribute to a combined candidate.

For example, a runner can validate a proposal and its first check.

```python
from decision_check import transition_candidate

limits = dict(baseline_id="v0", slots=2, max_depth=3, budget=20)
pool = transition_candidate([], "a", "PROPOSED", **limits)
pool = transition_candidate(pool, "a", "CHECKED", cost=1, **limits)
pool = transition_candidate(pool, "b", "PROPOSED", parents=["a"], **limits)
```

Root depth is one. The slots count active candidates including pauses.
A dependent combination takes the prep's slot but costs a second patch.
Use the available search budget after reserves and include non-pool costs
once via `other_spent`. Pass a unique `confirmation_id` on the transition
to `CONFIRMED`. After `LANDED`, call `invalidate_stale(pool, new_baseline_id)`
and update the contract context for subsequent comparisons. The runner
records real costs even if validation refuses a transition.

## Shared failure memory

Record `hypothesis_id`, `branch_id`, `expected_saving`, `observed_cost`,
`failed_assumption`, `failure_scope`, `budget_spent`, `revisit_condition` and
`evidence_ref` per attempt. Use a stable `attempt_id` for retries of ledger
writes and a fresh one for actual reruns. Share findings across branches.
Distinguish implementation, direction, proxy, resolution, unknown and infra.
Only an isolated unavoidable cost supports a direction-level conclusion.
Consult the ledger before revisiting. Summaries never prune automatically.

## State and ledger

Keep one directory per line. The runner writes automatically after every
step, including failed and interrupted attempts. Query history on demand.

- The signed contract and dated amendments define the active rules.
- Atomically replace `state.json` with contract and revision references,
  landed hash, candidate/base/patch identity, stage, tier, last verdict,
  misses, budget spent and reserved, next action and evidence paths. Tag any
  floor estimates with their measured version and validity.
- Append to `ledger.jsonl` with run ID, hypothesis, direction, identities,
  stage, results and intervals, cost, deviations and raw log paths. Include
  amendments, failed attempts and corrections as new events.
  For a dead end, record the expected saving, observed offsetting cost or
  failed premise, budget spent and what new evidence would justify revisiting.
  Mark unknown causes explicitly. Check prior attempts before repeating one
  ([search and pruning](literature.md#profiling-and-search)).

The [reference helper](../scripts/line_state.py) supports `show` and
`find kind=candidate prefetch`. The default view is short. Use
`find --limit 0 kind=candidate` for all matches. Raw records stay on disk.

## Sessions and resuming

Resume in the same session or another. Reload before taking any action.
Keep a single writer under a lease. Append events with stable IDs, then
atomically save state with the last applied ID. These are separate writes.
Compare the snapshot with its ledger prefix. Replay only complete, verified
later events once. Pause on gaps, conflicting duplicates or torn records.

Reconcile the contract and amendments, actual checkout, candidate diff,
ledger tail, budget and in-flight artifacts. Stop on inconsistent state.
Resume from the last verified stage. An incomplete run is invalid. Charge its
cost and use a new attempt ID only under the contract's retry policy. Never
reconstruct evidence from conversation history.

## Runner and resource isolation

Coordinate workers through one runner protocol. Allocate isolated resources
or timed leases for the approved hosts, devices or replicas. Check ownership
and expiry before use and promotion. Stop conflicting work on lease loss.
Keep builds and profiling from interfering with timing.

1. Verify contract, baseline, candidate, workload and actual build identities.
2. Enforce stage prerequisites, resource isolation, budget and final reserve.
3. Persist verdicts, evidence paths, costs and recovery state automatically.
4. Reject stale or incomplete evidence before advancing or landing.

Apply the same controls to ad-hoc commands and record their purpose.
Keep full output on disk and bound noisy stdout. Return a short verdict and
log path, plus the first error on failure. Preserve the actual exit code.
Source, disassembly and ledger inspection have no mandatory reading caps.

Verdicts have three states:

| Verdict | Meaning |
|---|---|
| `PASS` | the step ran to the end and its check holds |
| `FAIL` | the step ran to the end and its check does not hold |
| `INFRA` | the step could not judge: a missing tool, a lost connection, a full disk, an occupied lock |

`INFRA` never rejects a hypothesis, changes the miss count or counts as a
killed mutant. Charge the cost. Retry only after fixing the cause and only
under the agreed policy. Record [host noise](decision-rule.md#host-noise)
as reason `HOST_NOISY` under `INFRA`. Keep mutation build errors and timeouts
under `INFRA` even when a tool reports a kill.

## Timing reuse

Skip redundant timing for the same candidate (for example after test-only
edits) only if the original run is complete and the entire key matches.

- Both [artifact manifests](evidence.md#artifact-identity), baseline ID,
  pairing design, host set, workload inputs, seeds, pacing and reset.
- Loaded runtime dependencies, environment and observed host configuration.
- Harness and evaluator identities, measurement stage and full active contract.

A missing field rules out reuse. Log reuse with the original run ID. Never count
a cached observation as a fresh pair, confirm a distinct candidate from cache,
or skip exact-tree correctness checks. Final comparisons always use fresh data.

## Optional implementation choices

- A `PreToolUse` hook can redirect accidental bypasses to runner verbs.
  The runner itself enforces eligibility.
- Three equal-length worktrees (`base`, `cand`, `mut`) can isolate mutations
  and avoid rebuilds. Normalize build paths and verify separate builds by A/A.
  Isolate mutants and preserve unrecorded changes.
- A project using blog cards may export them alongside the skill. Pin only
  the guidance actually used. No blog checkout or hook is required.

## Two-step candidates

If enabled at opening, allow one pending prep refactor and one dependent
follow-up ([search literature](literature.md#profiling-and-search)).
Declare both before starting. Charge both
steps to budget and count both against a patch cap. Keep the prep local
and check its correctness. Never promote it alone or use it as the baseline.

Screen the combined diff against the last landing. Require fresh confirmation,
guards and exact-tree checks for the combination. Land both changes atomically
or drop both. Count one hypothesis, adding one miss only on a valid failure.
Never extend the branch or reopen a miss. A different landing invalidates it.

## Measuring against the landed version

- Formal screens and confirmations use the current landing. Exploration
  parents only explain the diff. Retain the opening version for final comparison.
- Refresh hotspot evidence after each landing. Use callgrind and
  [C/D probes](floors.md#when-to-measure-them-in-a-continuous-line) on demand.
  Match profiling to the timed region (e.g. Callgrind `--collect-atstart=no`
  with `--toggle-collect` on the timed function) or report any boundary mismatch.
- Apply [the required checks](decision-rule.md#which-check-runs-when) before
  spending timing budget and again as specified on the exact tree to be landed.
  Use [local diagnostics](evidence.md#profiling-and-local-screens) for ranking.
- Results of candidates screened against the previous version are stale once
  something lands: rebase and screen them again as new candidates, or drop them.

## Ending

When a stop rule fires, run all applicable uncached correctness checks on
the exact final tree. Resolve failures before reporting a gain.

**Routine.** Use the reserve for a fresh comparison of `v0` and `v_final`
on representative inputs under the declared host set and pairing design.
Report aggregate intervals and guards only. This cannot establish
individual patch effects or exclude intermediate regressions. With no landings
report the unchanged baseline and no gain.

**Attribution, charts or publication.** Opt into a full-chain re-measure.
Interleave `v0..vk` in one matched campaign with the planned rounds. Keep all landed
versions, including adjacent regressions (interval wholly slower) and unresolved
steps (interval contains zero). Follow the [chart rules](convergence.md).
Never splice confirmations from separate sessions into a curve.

Report the stop condition, chain, candidates and confirmation count, budget
used and remaining, open directions and any limitations. Report distances
only to valid floors measured on the version in question.
