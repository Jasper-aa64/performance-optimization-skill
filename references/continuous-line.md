# Continuous line

A continuous line promotes each confirmed and verified candidate to the
baseline for the next hypothesis. The [core rules](../SKILL.md) apply throughout.

## Opening authorization

Sign a separate contract before the first run. Keep it immutable and
reference it by path from `state.json`. Record the following.

- the revisions of the skill, evaluator and any cards used. The contract
  governs the line even if guidance later changes. Use frozen exports in
  Paper/Audit mode. Routine runs can reference the recorded revisions directly.
- model and reasoning effort for patch generation;
- total budget in the project's unit, the candidate cap, and the part reserved
  for the final re-measure;
- allowed changes, and what stays frozen: data layout, threads and cores,
  workload parameters, the build configuration and host state recorded in the
  contract, the timing boundary;
- the screening rule, [all targets or a feature-specific subset](decision-rule.md#workload-targets-and-guards),
  guard tolerances for the remaining cells and other metrics, and the
  [confirmation plan](decision-rule.md#fast-and-fine-resolution), including
  any deterministic tier selection and calibration rule. If subsets vary by
  hypothesis, freeze the selection criteria at opening and record each subset
  and its rationale before screening.
- the [change-triggered checks](decision-rule.md#which-check-runs-when),
  the final comparison and its sample size;
- the stop rule: budget spent, N consecutive hypotheses without a landing, or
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

The [reference helper](../scripts/line_state.py) supports `show` and
`find kind=candidate prefetch`. The default view is short. Use
`find --limit 0 kind=candidate` for all matches. Raw records stay on disk.

## Sessions and resuming

Use one continuous session with native auto-compaction by default. The runner
automatically reloads state before the next action after compaction, interruption,
quota pause or session change. A session-start integration can do this too.

Reconcile the contract and amendments, actual checkout, candidate diff,
ledger tail, budget and in-flight artifacts. Stop on inconsistent state.
Resume from the last verified stage. An incomplete run is invalid. Charge its
cost and use a new attempt ID only under the contract's retry policy. Never
reconstruct evidence from conversation history.

## One runner

Use one entry point across hosts for build, tests, screen, confirmation,
sanitizers, mutations and landing. It must always do four things.

1. Verify contract, baseline, candidate, workload and actual build identities.
2. Enforce stage prerequisites, exclusive host lock, budget and final reserve.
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

`INFRA` never rejects a hypothesis, adds a miss or counts as a killed
mutant. Charge the cost. Retry only after fixing the cause and only under
the agreed retry policy. Report a mutant that fails to compile separately.

## Timing reuse

Skip redundant timing for the same candidate (for example after test-only
edits) only if the original run is complete and the entire key matches.

- Actual benchmark binary hashes for both arms, baseline revision and workload
  including inputs, seeds, pacing and reset.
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
  In any setup isolate mutants, preserve unrecorded changes and keep builds
  and mutation runs off the timing host during measurement.
- Frozen skill/blog exports are optional in routine work. Paper/Audit mode
  retains them with the pinned revisions.

## Measuring against the landed version

- The baseline arm of every screen and confirmation is the current landed
  version. The original appears again only in the final re-measure.
- Refresh hotspot evidence after each landing. Use callgrind and
  [C/D probes](floors.md#when-to-measure-them-in-a-continuous-line) on demand.
  Match profiling to the timed region (e.g. Callgrind `--collect-atstart=no`
  with `--toggle-collect` on the timed function) or report any boundary mismatch.
- Before spending timing budget (`screen` / `confirm`), dry-run all mutation
  rules against the candidate tree (no compilation; classify stale/broken rules
  as `INFRA` so fixing them does not waste confirmation runs or count as a miss).
  Optionally compare `nm -C` / `objdump -dC` on hot call sites between baseline
  and candidate binaries as a diagnostic hint for accidental outline regressions
  (measured data still decides).
- After confirmation, run [the required checks](decision-rule.md#which-check-runs-when)
  on the exact tree to be landed.
- Results of candidates screened against the previous version are stale once
  something lands: rebase and screen them again as new candidates, or drop them.

## Ending

When a stop rule fires, run the full uncached correctness and mutation
suites on the exact final tree. Resolve failures before reporting a gain.

**Routine.** Spend the reserved budget on fresh randomized pairs of `v0`
and `v_final` on the same host and representative workload. Report the paired
intervals and guards for aggregate improvement only. This cannot establish
individual patch effects or exclude intermediate regressions. With no landings
report the unchanged baseline and no gain.

**Attribution, charts or publication.** Opt into a full-chain re-measure.
Interleave `v0..vk` in one session with the planned rounds. Keep all landed
versions, including adjacent regressions (interval wholly slower) and unresolved
steps (interval contains zero). Follow the [chart rules](convergence.md).
Never splice confirmations from separate sessions into a curve.

Report the stop condition, chain, candidates and confirmation count, budget
used and remaining, open directions and any limitations. Report distances
only to valid floors measured on the version in question.
