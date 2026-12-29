---
name: perf-hone
description: Diagnose code-performance bottlenecks, develop bounded optimization patches, or evaluate existing patches using the project's performance harness and reproducible evidence. Use for agent-managed performance optimization (one candidate, or a continuous line that keeps landing confirmed patches under one opening authorization), profiling-guided C/C++ work, performance-patch evaluation, and the final convergence chart of an optimization line; not general refactoring, financial trading advice, or training a new statistical judge.
---

# PerfHone 0.0 (`perf-hone`)

Guide the agent; reuse the harness. This skill does not implement a statistical
judge, certify a universal error bound, or grant permission to publish changes.

## Choose the requested scope

| Request | Work permitted within the request |
|---|---|
| Diagnose / explain a bottleneck | Read source and existing evidence; explain hypotheses. Do not edit target code or launch builds/profiling unless that execution is in scope. |
| Optimize | Establish a bounded experiment, then generate and evaluate a scoped patch. Confirm the patch-generating model before generation. |
| Optimize continuously | One line under one opening authorization: each confirmed candidate lands and becomes the baseline for the next, until a stop rule written in advance fires. See *Run a continuous line*. |
| Evaluate an existing patch | Preserve patch identity; use existing evidence or the authorized measurement plan. Do not generate a replacement patch. |

For ambiguous "make it faster" requests, start with read-only discovery and a
concrete plan. Ask only for choices that materially affect scope, budget, or
authority. Do not make the user reapprove each ordinary command in an already
authorized bounded run.

## Choose the evidence mode

- **Core (default).** Verify correctness, screen, confirm on fresh pairs and
  check guards. End a continuous line with a fresh aggregate comparison of
  `v0` against `v_final`.
- **Paper/Audit (opt-in).** Freeze skill and blog exports, randomize
  code layouts across builds of both arms and account for multiple tests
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
| L3 Single-core on-CPU | Use Roofline for streaming throughput and bandwidth limits. On bare-metal Linux with supported counters, use Top-Down Microarchitecture Analysis (TMA) for control flow and latency. The two methods complement each other. Without a PMU, use [C/D probes](references/floors.md) on demand. |

Missing counters are unknown. An on-CPU sample can include memory stalls.
Use project traces, counters or service statistics where appropriate.

### Where to read next

Blog paths are relative to the local clone of
https://github.com/Jasper-aa64/Jasper-aa64.github.io. Both languages share
`{#id}` anchors. See `content/posts/low-latency-perf-profiling.md` for perf
and `content/ref/bottlenecks.md` for the bottleneck reference.

| In hand | Read next |
|---|---|
| perf chosen, nothing measured yet | perf special `{#commands}`, `{#before}`; probe counters first (`{#demo-probe}`): `<not supported>` or 0 means unavailable, so sample with `cpu-clock` and use annotate (`{#events}`) |
| Report shows bare addresses | `{#symbols}`: stripped binary, or a path under `/tmp/perf-` that perf before 6.11 reads as a JIT map |
| perf stat output | `{#stat-ratios}` |
| perf report output | `{#report-lines}`; annotate any function with >= 20% of samples, then `{#annotate-scan}` (samples often land one instruction after the slow one) |
| The development host is a virtual machine, or the counter probe failed | [working on a virtual machine](references/virtual-machine.md): which counters to distrust, and how sampled time, callgrind instruction counts and `strace` together replace IPC and miss rates |
| One machine can count but not time, or time but not count | [splitting the work across machines](references/splitting-machines.md): which machine takes which job, and the checks before a small difference counts |
| No hardware counters, and loads dominate annotate or the time may be waiting for memory | [the two floors](references/floors.md), in place of the IPC and miss-rate readings that `{#stat-ratios}` and annotate check 6 ask for |
| Threads contend, or throughput stops scaling with cores | `{#c2c}`, `{#scaling}` |
| A profile or source signal | `grep -rH "^signal:" --include="*.md" --exclude="*.zh.md" <blog-root>/content/bottlenecks` (one line per card; rendered as `{#lookup}`), then read only the matching card `content/bottlenecks/<id>.md`; if none matches, propose an evidence-backed hypothesis directly (`card=none`) |
| Writing new code | bottleneck reference `{#new-code}`, `{#isa-dispatch}` |
| A long fix such as SIMD widening | the card's `source:` file, plus its `-impl.md` sibling if any, in intel/intel-performance-skills at commit 3e33aec |
| Why a bottleneck costs time | the posts the card links to |

Cards suggest fixes. Every candidate, including one with `card=none`, needs
the same evidence, correctness checks and fresh confirmation.

## Discover before invoking

Identify the target and harness repositories, local instructions and working
changes. Preserve user changes. Check the project's adapter, runner, evaluator,
locks, evidence schema and verdict labels. Inspect unfamiliar commands first.
Even `--help` or `--dry-run` can write files.

Without an adapter, execution requires an authorized frozen baseline package
(target build, workload, metric with units and correctness gate), host and
budget. Establish pairing, reset and calibration locally. Otherwise limit
work to read-only diagnosis. Never import another project's thresholds.

## Project adaptation boundary

Accept a new measurement entry before using its numbers.

- Verify reproducible reset. Require randomized paired A/A intervals to
  contain zero and detect a known slowdown at the declared resolution.
  Preserve raw samples, arm identities and units.
- Verify each arm's actual flags and build configuration against build records.
- Check every contracted output in order, intermediate extrema and dropped
  updates against the oracle. Compare the full final-state hash after the timer
  stops across the checked run and every timed arm. Transient errors can cancel
  before that hash. Exercise them separately and record any remaining gaps.
- Prove the oracle catches representative faults. Use the
  [change-triggered checks](references/decision-rule.md#which-check-runs-when)
  at opening, before landing and at final acceptance.

## Establish the experiment contract

Before any new build, benchmark or profiling run, record the target revision and
workspace changes, workload/fixture identity, metric and units, allowed changes,
correctness checks, evaluator version/policy source, execution host, result path,
candidate/run/time limits and stop conditions. Include warmup, reference runs,
replication, failures and retries in the budget; distinguish pairs from arm runs.
Use an agreed budget, not a copied historical 30-minute or 0.5% default.

Also record, before the first run:

- Build configuration: compiler and version, optimization level and every
  flag, build type, LTO/PGO, sanitizers. It matches the build that runs in
  production, or a target the user names. When nobody knows how production is
  built, ask or record the gap; never take the repository's default as the
  answer. A debug, unoptimized or sanitizer build measures nothing: its runs
  count for correctness only.
- Workload distance: how the fixture differs from the production workload -
  data shape and mix, rates and bursts, concurrency, cache and page state,
  connection and failure behavior. A synthetic fixture is fine for screening;
  the differences decide what the real-workload check before landing must
  cover. State the distance separately for each major cost of the program; a
  fixture can be closer to production on one dimension and further on another,
  so do not call it 'closer' overall.
- Host state: CPU model, frequency policy and turbo, pinning and isolated
  cores, other load and how it is kept out (a lock, a quiet window), huge
  pages, NUMA placement, warmup. Record what was observed, not what was
  intended. A setting changed for the run is restored afterwards, and both
  values are written down.
- Guard metrics: what must not get worse while the target metric improves -
  resident and peak memory, startup or ready time, CPU used by other threads
  and processes, throughput, the other tail of the distribution - each with a
  tolerance. A guard without a tolerance is reported, not judged. Peak RSS is
  reported by default rather than hardcoded as an automatic pass/fail gate;
  only set a hard memory ceiling when the project explicitly needs one
  (otherwise 1-2 OS pages of allocator jitter can falsely reject real speedups,
  see [guard tolerances](references/decision-rule.md#what-to-use-instead)).

Missing metric targets need not block read-only diagnosis. They do block claims
that an unspecified target was met. Missing executables, occupied locks or broken
recordkeeping block affected execution; never invent a repaired historical ledger.

For a new AI patch, obtain explicit user confirmation of model and reasoning
effort for this batch. Reconfirm on a new batch or model change; in a continuous
line the opening authorization is that confirmation for every candidate, and
only a change of model, effort or backend needs a new one. Check the actual
backend invocation matches that confirmation; metadata alone is insufficient.
Do not silently fall back to a different model/provider. If unsupported, stop
generation and offer the supported options without choosing for the user.
Ordinary build/timing commands and evaluation of a supplied patch do not require
choosing a generating model. Record any unavailable historical provenance honestly.

## Diagnose, patch and measure

Use the [evidence checklist](references/evidence.md). Connect the hot source
and invariants to runtime evidence and, where relevant, the actual assembly,
CPU and compiler flags. Quantify the hotspot's share of the end-to-end metric
and the maximum saving from removing it. Refresh that evidence after landing.

Keep one reviewable hypothesis per candidate. Account for rare paths and work
moved outside the timer. Keep workload, oracle, metric boundary and gate fixed.
Run build, tests and output checks before timing. After confirmation, require
[risk-based sanitizers and mutations](references/decision-rule.md#which-check-runs-when)
on the exact tree before landing. Concurrent changes require concurrency checks
in every mode.

Preserve raw samples, artifacts, deviations and invalid attempts. Verify arm
identity from the execution plan. Never discard inconvenient samples or mix
instrumented profiling runs into promotion timing.

## Screen candidates, confirm separately

Freeze target workloads, screening rule, candidate cap and separate stage
budgets in the contract. Count all variants and iterations. Confirm at most
one variant per hypothesis, the best screened. Use only fresh confirmation
data for the verdict and reported gain.

Follow the [decision rule](references/decision-rule.md) for randomized paired
intervals, multiplicity and A/A-calibrated sample sizes. Freeze Fast/Fine
selection rules before screening and the chosen tier before confirmation.
Never extend a near miss or switch tiers for a second chance.

Size guards independently. Report every guard. An interval wholly beyond
tolerance on the worse side blocks landing unless the user explicitly accepts
the tradeoff.

Changing or combining performance patches creates a new candidate requiring
fresh evidence. For test-only edits see [timing reuse](references/continuous-line.md#timing-reuse).

## Run a continuous line

Open a [continuous line](references/continuous-line.md) only under explicit
authorization fixing model, effort, scope, budget, candidate cap, gates,
stop rules and final measurement reserve. If the harness cannot use a landed
version as baseline, report the gap and limit the run to ordinary optimization.

1. Accept the measurement entry. Use [C/D probes](references/floors.md)
   only when the diagnosis or a valid floor-based stop needs them.
2. Gather current evidence. Screen and confirm against the latest landed
   version. A landing invalidates pending comparisons against its predecessor.
3. After all checks pass, land the exact candidate as the new baseline.
   Record every outcome. A failed implementation only closes a direction
   if measurements isolate an unavoidable cost of that direction.
4. Continue in the same session until a contracted stop fires. The runner
   verifies identities, enforces stage order, locking and budget, persists
   state and evidence, and rejects incomplete or stale records. Reload state
   automatically after compaction or interruption.
5. Run full uncached correctness checks and the
   [reserved final comparison](references/continuous-line.md#ending).
   Only a full-chain re-measure supports a convergence chart.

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

Before asking to push or merge:

1. Run full uncached correctness, sanitizer and mutation suites on a clean
   export of exactly the commit to be pushed, built with the contract's build
   configuration.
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

Report briefly in the user's language: what changed or was diagnosed; what evidence
supports it; what remains unknown; measured cost; next authorized action. Link the
patch and evidence using real absolute paths. Separate local commit, remote push
and PR status. Give a useful intermediate result without calling a plateau
"convergence" or a fixture test "live performance validation".
