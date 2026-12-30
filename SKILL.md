---
name: perf-hone
description: Diagnose performance bottlenecks, optimize source or build configuration, evaluate patches and chart confirmed gains across languages and workloads. Use for profiling, bounded experiments or continuous optimization with reproducible evidence and fresh confirmation.
---

# PerfHone 0.1 (`perf-hone`)

Start with the project's harness and the rules here. The bundled guides are
self-contained. Consult the [literature](references/literature.md) for sources.
The project supplies its evaluator. This skill grants no publishing authority.

## Choose the requested scope

| Request | Work permitted within the request |
|---|---|
| Diagnose / explain a bottleneck | Read source and existing evidence; explain hypotheses. Do not edit target code or launch builds/profiling unless that execution is in scope. |
| Optimize | Establish a bounded experiment, then generate and evaluate a scoped change under the applicable authorization. |
| Optimize continuously | Explore within one opening authorization. Advance a single baseline only after confirmation and verification. Stop under the agreed rules. |
| Evaluate an existing patch | Preserve patch identity; use existing evidence or the authorized measurement plan. Do not generate a replacement patch. |

For ambiguous "make it faster" requests, start with read-only discovery and a
concrete plan. Ask only for choices that materially affect scope, budget, or
authority. Do not make the user reapprove each ordinary command in an already
authorized bounded run.

## Choose the evidence mode

- **Core (default).** Verify correctness, screen, confirm on fresh pairs and
  check guards. End a continuous line with a fresh aggregate comparison of
  `v0` against `v_final`.
- **Paper/Audit (opt-in).** Freeze the dependencies actually used, randomize
  code layouts where applicable across both arms and account for multiple tests
  across the line. Interleave `v0..vk` for attribution and
  [convergence charts](references/convergence.md).
- **[Low-Latency](references/low-latency.md) (opt-in).** Add the relevant
  fidelity checks to either mode. They are required for production low-latency,
  tail or cross-core claims. Otherwise scope findings to the measured fixture.

## Choose the diagnostic path

L0 is mandatory before trusting numbers. For L1-L3, start with existing
evidence and investigate the first plausible constraint. Skip layers already
ruled out. Read-only diagnosis can propose hypotheses without launching tools.

| Layer | What to check |
|---|---|
| L0 Measurement validity | Verify the timed boundary, reset, arm identity, A/A noise, sensitivity, output parity and workload distance. Fix invalid measurements first. |
| L1 Architecture, OS and I/O | Compare stage wall and CPU time. Look for redundant work, blocking, syscalls, kernel networking and scheduling jitter. |
| L2 Concurrency and cross-core | Check scaling, lock waits, queue depth, false sharing and cross-core handoff costs. |
| L3 On-CPU | Use Roofline for throughput and bandwidth limits. Use Top-Down Microarchitecture Analysis (TMA) when the CPU, PMU and profiler support it. Try [C/D probes](references/floors.md) only for separable compute and memory paths. |

Missing counters are unknown. An on-CPU sample can include memory stalls.
Use project traces, counters or service statistics where appropriate.

### Where to read next

| Observation | Next check |
|---|---|
| Unclear time attribution | Align stacks, symbols, clocks and denominator with the timed region. Separate waits from on-CPU samples. |
| Suspect counters or virtualized host | [Probe support](references/virtual-machine.md) with known work before interpreting zeros. Check event definitions and multiplexing. |
| Different host capabilities | [Assign tasks by capability](references/splitting-machines.md) and compare under matched conditions. For ETW see [Windows](references/windows-machine.md). |
| Weak scaling | Vary concurrency under controlled load. Trace waits and transfers against thread placement. |
| Hot code or a suspicious change | Inspect callers, invariants and [profiles](references/evidence.md#profiling-and-local-screens). Verify generated code where relevant. |
| Instruction fetch pressure | Test the [layout hypothesis](references/decision-rule.md#code-layout-frontend) against competing explanations. |

Optional project cards, blogs and vendor manuals can suggest fixes.
Record their revisions when used. A direct hypothesis backed by evidence
is sufficient. Apply the same correctness and confirmation rules either way.

## Discover before invoking

Identify the target and harness repositories, local instructions and working
changes. Preserve user changes. Check the project's adapter, runner, evaluator,
locks, evidence schema and verdict labels. Inspect unfamiliar commands first.
Even `--help` or `--dry-run` can write files.

Without an adapter, execution requires an authorized frozen baseline package
(target build, workload, metric with units and correctness gate), resources and
budget. Establish pairing, reset and calibration locally. Otherwise limit
work to read-only diagnosis. Never import another project's thresholds.

## Project adaptation boundary

Accept a new measurement entry before using its numbers.

- Verify reset and arm identity. Under the selected design, require A/A
  intervals to cover the null and a deliberate slowdown to be detected at
  the declared resolution. Preserve raw observations and units.
- Verify each [artifact manifest](references/evidence.md#artifact-identity)
  against what actually ran. Group identical content, retaining every cost.
- Choose an oracle for observable behavior and prove it detects representative
  faults. Check the timed path too, outside the timer where possible.

### Route correctness checks

Combine [checks by risk](references/decision-rule.md#correctness-routing).

- [State machines](references/decision-rule.md#stateful-validation) need
  differential fuzzing, linked event floors, intermediate behavior and anchors.
- [LLVM](references/decision-rule.md#llvm-validation) supports Alive2 for
  bounded IR refinement and Mull for C/C++ Clang/LLVM diff mutation.
  Mutation build or framework failures and timeouts are `INFRA`.
- Use property tests and applicable Miri checks for Rust, stress and race
  detection for concurrency, error bounds and special values for numerics.
- Follow the [check schedule](references/decision-rule.md#which-check-runs-when)
  through opening, timing, landing and final acceptance.

## Establish the experiment contract

Before any new build, benchmark or profiling run, record the target revision and
workspace changes, workload/fixture identity, metric and units, allowed changes,
correctness checks, evaluator version/policy source, host set, result path,
candidate/run/time limits and stop conditions. Include warmup, reference runs,
replication, failures and retries in the budget; distinguish pairs from arm runs.
Reserve final measurement capacity before exploration.

Also record, before the first run:

- Target configuration and actual toolchain, flags, runtime, dependencies,
  optimization profiles and instrumentation. Distinguish diagnostic builds
  from the named performance target. Document any gap to deployment.
- Workload distance by cost component. Include shape, rates, concurrency,
  cache state, startup and failure paths where relevant. Plan representative
  checks to cover the gaps left by synthetic screening.
- Observed resource conditions. Record host or replica set, load, isolation,
  placement, frequency policy and warmup as applicable. Log and restore
  temporary settings.
- Guard metrics and tolerances. Choose relevant capacity, memory, latency,
  throughput or resource costs. Undeclared tolerances imply reporting only.
  Honor hard limits separately from statistical guards.

Missing metric targets need not block read-only diagnosis. They do block claims
that an unspecified target was met. Missing executables, occupied locks or broken
recordkeeping block affected execution; never invent a repaired historical ledger.

Follow user and project authorization for patch generation. Verify the actual
backend against any restrictions. Record provenance and unknowns. If a
required configuration is unavailable, pause affected generation and disclose
the gap. Never switch outside the authorization.

## Choose the search strategy

Use the [search guide](references/continuous-line.md#search-strategy).

- Try Beam for several plausible directions and cheap predictive screens.
  Explore serially or with isolated resources. Keep one landed chain.
- Prefer a single chain when confirmation is expensive without a useful
  proxy or gains approach resolution. Use a [two-step candidate](references/continuous-line.md#two-step-candidates)
  for a necessary prep and dependent edit. Accept the combination atomically.
- Record [branch lineage](references/continuous-line.md#branch-pool) and
  [shared failure evidence](references/continuous-line.md#shared-failure-memory).
  Fusion gets a new ID, checks, screen and independent confirmation.

## Separate source and build gains

Use the [two-phase plan](references/decision-rule.md#build-and-layout-optimization)
and collect [layout evidence](references/evidence.md#layout-evidence).

- Phase A measures source logic with a frozen build, `S0+B0 -> S1+B0`.
- Phase B freezes accepted logic, `S1+B0 -> S1+B1`. Where supported try
  hot/cold separation, alignment, PGO, then BOLT or Propeller.
  `-falign-*` controls local alignment only. PGO can change inlining and
  vectorization alongside layout. Separate training and acceptance inputs.
- Independently remeasure `S0+B0 -> S1+B1` for total end-to-end gain.

## Diagnose, patch and measure

Use the [evidence checklist](references/evidence.md). Connect the hot source
and invariants to runtime evidence and, where relevant, the actual assembly,
CPU and compiler flags. Quantify the hotspot's share of the end-to-end metric
and the maximum saving from removing it. Refresh that evidence after landing.

Keep one reviewable hypothesis per candidate. Account for rare paths and work
moved outside the timer. Keep workload, oracle, metric boundary and gate fixed.
Log [pre-existing baseline defects](references/evidence.md#baseline-defects) separately.
Run build, tests and output checks before timing. After confirmation, require
[risk-based checks](references/decision-rule.md#which-check-runs-when)
on the exact tree before landing. Concurrent changes require concurrency checks
in every mode.

Preserve all raw samples, artifacts, deviations and invalid attempts. Verify
arm identity against the execution plan. Use
[local probes](references/evidence.md#profiling-and-local-screens) only to
diagnose and rank. Confirm on the complete target without diagnostic probes.

### Choose a pairing strategy

Freeze the [design](references/decision-rule.md#pairing-strategy) before data collection.

- Use randomized serial AB/BA for isolated or contention-sensitive work.
  Configure [HOST_NOISY](references/decision-rule.md#host-noise) triggers
  and same-baseline diagnostics before scoring.
- On shared hosts evaluate Duet [B4] for common jitter. Check interference,
  synchronization and sensitivity. For services consider blocked replicas.
- TUNA-style [B5] stability feedback can guide screening. Preserve all raw
  data. Keep the declared formal confirmation procedure unchanged.
  See [noise literature](references/literature.md#noise-and-sequential).

## Screen candidates, confirm separately

Freeze target workloads, screening rule, candidate cap and separate stage
budgets in the contract. Count all variants and iterations. Confirm at most
one variant per hypothesis, the best screened. Use only fresh confirmation
data for the verdict and reported gain.

Use the [decision rule](references/decision-rule.md) for selection, multiplicity
and A/A calibration. Freeze fixed sample sizes and any Fast/Fine selection
rule before screening. Lock the tier before confirmation. Never extend a
near miss or switch tiers for a second chance.

Size guards independently. Report every guard. An interval wholly beyond
tolerance on the worse side blocks landing unless the user explicitly accepts
the tradeoff.

Changing or combining performance patches creates a new candidate requiring
fresh evidence. For test-only edits see [timing reuse](references/continuous-line.md#timing-reuse).

## Run a continuous line

Open a [continuous line](references/continuous-line.md) under authorization
covering scope, generation policy, budget, caps, gates and stops. Reserve
final measurement. Check that the runner can advance its baseline.

1. Accept the measurement entry. Refresh evidence after each landing.
2. Explore from eligible parents. Screen and formally confirm the complete
   selected change against the current landing on separate data.
3. Advance only the exact verified candidate. Invalidate old comparisons.
   Record failures at the narrowest supported scope.
4. Resume across sessions only after reconciling state, ledger, actual
   artifacts, leases and budget. Stop on inconsistency.
5. Run uncached final checks and the [reserved comparison](references/continuous-line.md#ending).
   Only a full-chain re-measure supports a convergence chart.

### Helper scripts

- [line_state.py](scripts/line_state.py) persists snapshots and ledger events.
- [decision_check.py](scripts/decision_check.py) validates transitions,
  lineage, costs, identities, noise, coverage and mutation outcomes.
- [render_convergence_chart.py](scripts/render_convergence_chart.py)
  renders supplied TSV points. The project runs experiments and judges gains.

## Interpret and stop

Record the project's raw verdict, stage, sample count, validity and cost.
Missing stages or unknown labels require review. Never infer acceptance
from a completed process or bypass performance gates. Evidence alone grants
no permission to commit, merge, push or publish.

A correctness failure, failed screen or unconfirmed result ends the candidate.
Only infrastructure failures qualify for retries under the agreed policy.
Stop the run on budget exhaustion, invalid measurement, a scope violation
or a contracted stop. Record out-of-scope ideas without trying them. Keep the
target and gate fixed. A new hotspot within that target remains in scope.

Report the stop condition, confirmation count, unresolved directions and
scope of the result. Per-candidate intervals give no line-wide guarantee.

## Before landing, and after

Before handoff or an authorized merge:

1. Run the complete applicable correctness suite uncached on a clean export
   of the exact target tree, including required risk checks.
2. Re-check on the real or most representative workload the contract names:
   at least that outputs match the base version, and the target and guard
   metrics where that workload allows timing. Cover the differences listed
   under workload distance. If no such workload is reachable, say the result
   rests on the fixture alone.
3. Leave the means to catch a later regression: the benchmark entry with its
   workload and build configuration, and a test for each behavior a candidate
   could break, shown to fail on a deliberately broken version. Put them in
   the target repository when the allowed changes include it; otherwise hand
   them over as files.

A change to the build configuration, the host setup or code outside the
allowed scope is never mixed into a code candidate. It is proposed separately,
with its own measurement.

## Hand off in plain language

Use the user's language. State the change, evidence, cost, limitations and
next authorized action. Link real artifacts by repository path, URI or CI
link. Separate local commit, remote push and PR status. Limit performance
claims to the tested workload, builds and environment.
