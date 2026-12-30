# Decision rule for small effects

Read this when writing the screening and confirmation rules into a contract, or
when a candidate that won every round still failed the rule.

The numbers below are starting points. The contract fixes its own, before any
candidate data exists.

## Do not use the largest A/A difference as the threshold

A tempting rule is "the candidate must beat the largest difference seen between
two arms of the same build". It fails in both directions:

- the largest of n differences grows with n, so more A/A runs make the rule
  stricter while the noise stayed the same;
- one bad round sets the threshold for every later candidate;
- more confirmation rounds never lower it, so precision cannot be bought.

The same holds for any spread of single rounds, such as requiring the 5th to
95th percentile of the differences to stay below zero. That range describes one
round. It does not narrow with more rounds.

## Pairing strategy

Freeze reset, warmup, randomized assignment, estimand, independent sampling
unit and fixed sample count per cell. Validate A/A and sensitivity under the
chosen design. Account for clustering and serial dependence.

- Prefer randomized serial AB/BA for isolated resources or likely interference
  through shared cache, bandwidth, power or frequency. Check carryover.
- For common cloud jitter evaluate [Duet](literature.md#noise-and-sequential) [B4].
  Synchronize starts on separate cores and swap placements. Verify lower
  paired variance, symmetric interference and detection of known slowdowns.
  Calibrate a ratio interval and independent replication for this design.
  Do not transplant a serial difference test.
- For services match replicas or cross over in blocks by traffic, machine
  and time window. Account for shared load and clustered outcomes.
- In noisy tuning, validated [TUNA-style](literature.md#noise-and-sequential) [B5]
  stability screening or denoising may guide ranking under any design.
  Preserve raw data, including adverse samples. Keep formal confirmation
  unchanged. Never filter observations after seeing the result.

## What to use instead

For independent serial pairs with approximately normal differences or a
validated large-sample approximation, randomize order in each round.
Use `d = candidate - baseline`. For a lower-is-better metric, estimate

    interval = mean(d) +/- t(0.975, n-1) * sd(d) / sqrt(n)

At fixed variability the width falls roughly as `1/sqrt(n)`.

| Stage | Rule | Starting point |
|---|---|---|
| Entry acceptance | A/A interval covers the null and a deliberate slowdown of the declared effect size is detected | same number of rounds as a confirmation |
| Screening | mean difference points the right way | 6 rounds |
| Confirmation | interval lies wholly on the faster side of 0 | rounds fixed from the A/A sd and the declared effect size |
| Guard, tails included | fails when its whole interval exceeds tolerance on the worse side | independently sized pairs during confirmation |

- Declare guard tolerances for relevant resources or secondary workloads.
  Report others without gating. For [memory](literature.md#guards-and-benchmarks)
  consider a frozen baseline, the larger of a relative allowance and a byte
  floor above page jitter, or a time-weighted measure for sustained use.
  Enforce explicit capacity limits separately.
- Declare the smallest detectable effect for each resolution before any
  candidate data. It sets power and sample size only. Landing still uses the
  contracted interval rule.
- Fix the number of rounds from that effect and the largest `sd` seen across the
  acceptance sessions, not the most favorable one: about
  `(2.8 * sd / effect)^2` to detect it 80% of the time, plus two or three when n
  is small. Do not add rounds because a result came close.
- Report a rank-based estimate (Hodges-Lehmann) next to the mean. A large gap
  between them warrants checking outliers and skew before interpreting
  the interval.
- If the project has an earlier contract, start from its decision rule. Replacing
  it needs a written reason and the owner's agreement; a new project or a tight
  schedule is not a reason to improvise a weaker one.
- A miss is recorded as "not confirmed at this resolution", not "no effect".
- Report the interval next to the verdict, including for guards. A tail
  percentile with an interval of a microsecond cannot rule out a small
  regression; say so.
- Choose any robust metric or trimming rule from calibration data before
  evaluating candidates. Retain the full raw series.

## Selection and confirmation

A loose mean screen can rank many branches. Freeze the winner and exact
artifacts before collecting fresh data. Confirm at most one variant per
hypothesis. Under a true null, conditional on selection, a single valid
independent one-sided 2.5% test still has about **2.5%** false positives
for a continuous test at nominal size. The screen contributes no second test.

**0.0625%** requires two independent formal confirmations of that same
fixed null winner, both required to pass (`0.025 × 0.025`), independent
also of screening. Replacing a loser, repeated looks or more winners create
additional chances. Count all confirmations and plan line-wide control
separately. Fresh samples cannot remove persistent workload or layout bias.

## Workload targets and guards

Before screening, declare which cells must improve under one of two rules.
Use the same cells for screening and fresh confirmation.

- **All targets.** For a general change, every target cell must screen faster
  and confirm with its interval wholly on the faster side of the null (zero difference or unit ratio).
- **Target subset plus guards.** For a change specific to a workload feature
  (e.g. a high share of repeated inputs), name the subset and explain why it benefits.
  Apply the same speed rule to every cell in it. All remaining cells must pass
  their predeclared guards. A passing guard can still hide a small regression.

Never select targets from results. Trying different subsets across hypotheses
creates multiple chances to win. Report every confirmation in Core. For a
line-wide claim, predeclare the [adjustment](#several-intervals-in-one-decision)
across all hypothesis and subset choices.

## Fast and Fine resolution

One fixed resolution is sufficient. To use two, predeclare both detectable
effects, the calibration formula and an exhaustive selection rule before
screening. Calibrate each tier using the worst relevant A/A variability above.
Verify sensitivity at each resolution with a known slowdown. Freeze both pair
counts before the first screen.

- **Fast** targets large structural gains when the predeclared rule qualifies
  the hypothesis or its screen for the coarser resolution.
- **Fine** targets small changes and covers every ambiguous case.

Record the chosen tier and fixed pair count before the first fresh confirmation
pair. Use only the hypothesis or independent screening evidence to choose.
Do not pool stages, extend an inconclusive Fast run or retry a failed or
unresolved Fast candidate at Fine resolution. A valid miss ends the candidate.

Size each guard independently from its own variability and the regression
it must detect beyond tolerance. Collect those pairs in the same session.
A fast primary test never shortens the guard plan. Report uncertainty even
when the guard does not veto a landing.

Disclose the total confirmation count, including unsuccessful attempts.
Cell-level corrections do not control false landings across a whole line.
For Paper/Audit claims, predeclare the family of hypotheses and adjustment
across confirmations, including any repeated looks.

Core uses fixed pairs. Never treat opening A/A variance as a future bound
([sequential inference](literature.md#noise-and-sequential)).
Restrict sequential e-values, confidence sequences and online error spending
to Paper/Audit. Justify validity after selection and under variance drift,
including any retries. A noise probe cannot supply those guarantees.
For the risk of *any* false landing use familywise error control (FWER).
e-LOND controls the false discovery rate, a different target.

## Host noise

Before scoring wins or misses, compare paired SD at fixed stage boundaries
with a positive, predeclared cell threshold in the same units. Configure
the diagnostic count and reserve. One reference policy uses
`3 × max(A/A SD, timer resolution)` and two diagnostic pairs.
These are engineering choices, without a universal error guarantee.

- Below threshold proceed. At equality or above, collect fresh same-baseline
  A/A differences with matched reset, placement and cell. Exclude diagnostics
  from the estimate. Missing or invalid inputs block scoring.
- If any absolute diagnostic difference falls below threshold, retain
  the original rule and flag possible candidate variability.
- If all spike, record `INFRA / HOST_NOISY`. Invalidate the stage, charge
  all attempts, preserve data and leave misses unchanged. Resume only after
  A/A recovery under the retry policy. A wide interval alone buys no retry.

In [decision_check.py](../scripts/decision_check.py), pass the calibrated
threshold, observed SD and signed diagnostic differences in metric units to
`classify_host_noise`. An incomplete diagnostic series returns `TRIGGERED`
after an alert. `INVALID_INPUT` blocks the decision. `OK` permits normal
scoring only. The runner verifies that the baseline and conditions matched.

## Several intervals in one decision

A decision often reads m intervals, such as two inputs under two workloads.
Write down before screening which intervals it reads and how they combine.

- **Any one of the m can trigger the outcome**: an A/A check that fails when one
  interval excludes 0, a guard that fails on any workload, a winner named on any
  workload. Use `t(1 - 0.025/m, n-1)` in place of `t(0.975, n-1)`; for m = 4 that
  is a 98.75% interval. The chance of any false trigger then stays within 5%.
  Without it, four independent A/A intervals fail a sound entry about 19% of the
  time. The wider interval also resolves less: for m = 4 the 2.8 in the rounds
  formula becomes 3.3, and a corrected guard misses more small regressions, so
  report its interval.
- **All m must hold**, as when a landing needs every target workload to be
  faster: keep 95%. Requiring all of them does not raise the chance of a false
  landing. Power multiplies instead: two independent workloads at 80% each pass
  together 64% of the time. Plan extra rounds (3.2 in place of 2.8 gives each of
  two 90%, about 80% together). Retrying a failed confirmation and accepting
  either success creates another chance at a false landing.

## Code layout variation

[Layout spread](literature.md#measurement-and-layout) measures timing variation
across builds of the same source with different code placement (e.g. link order
or padding). A/A pairs
at one layout cannot estimate it. When gains approach that spread, limit Core
claims to the measured binaries. More pairs at one layout cannot isolate the
source effect. For attribution, use Paper/Audit with multiple independently
randomized layouts of both arms. Count identical executable SHA-256 values
as one build, even across rebuilds. Keep the run records and costs. Distinct
hashes alone cannot establish independent layouts (metadata can differ).

## Build and layout optimization

| Phase | Fresh comparison | Interpretation |
|---|---|---|
| A | `S0+B0 -> S1+B0` | Change source logic. Freeze compiler, flags, linkage, profile inputs and target build. Record actual layout drift. |
| B | `S1+B0 -> S1+B1` | Freeze accepted logic. Vary only authorized annotations, build or layout strategy. |
| End to end | `S0+B0 -> S1+B1` | Independently measure total gain on representative inputs. Do not add stage percentages. |

Keep each phase on the same landed chain. Confirm incremental candidates
against its current tip. Reserve direct phase comparisons for phase claims.
Log [layout evidence](evidence.md#layout-evidence) and recheck correctness,
guards and deployment compatibility for each selected artifact.

### code-layout-frontend

- **Signal.** Frontend Bound, fetch latency or bandwidth pressure, I-cache
  or iTLB misses, reduced decoded-stream buffer (DSB) delivery.
- **Confirm.** Map hot addresses to disassembly. Compare code size, cold
  blocks in hot paths, loop alignment and fetch boundaries.
- **Exclude.** Check event validity, misprediction refetch and decoder
  limits before attributing stalls to layout.
- **Fix.** Try hot/cold hints or splitting, function/loop/jump alignment,
  PGO, then [BOLT or Propeller](literature.md#build-and-layout-optimization).
  Skip unsupported or already exhausted options. Adding `-falign-*` changes
  the build and controls local alignment only. PGO may also change inlining
  and vectorization. Attribute the gain to the build unless isolated.
- **Verify.** Separate profile training from acceptance data. Confirm end
  to end on fresh samples. Recheck frontend signals, size, other workloads
  and regressions. A counter change alone cannot establish a speedup.

## Order candidates by how they save time

Write down what the candidate saves before measuring it.

- Less work - fewer lookups, allocations, conversions: rank by instructions
  saved. Use Callgrind only after verifying proxy repeatability and relevance.
- Less waiting - prefetch, cache-line ownership, locks, wakeups, system calls:
  prioritize the contracted timing screen. These may execute more instructions and still be
  faster, and callgrind models neither cache-line transfers between cores nor
  the kernel.

Instruction counts rank and explain. They never land a candidate.

## Correctness routing

Choose the observable contract before search. Exercise the actual timed path
and compare results outside the timer when possible. Characterize baseline
nondeterminism first. Combine applicable checks across risks.

| Risk or toolchain | Evidence |
|---|---|
| Pure, bitwise or SIMD kernels | Boundary and differential tests, including alignment and remainder cases. Use Alive2 for supported local IR. |
| Stateful behavior | Independent model, differential fuzzing, linked events and anchors below. |
| C/C++ | Native and differential tests, applicable sanitizers and mutation tools. Prefer Mull for compatible Clang/LLVM builds. Use native equivalents with GCC/MSVC. |
| Rust | Property and differential tests, Miri where applicable. Validate compatible IR separately. |
| Concurrency | Ordering, safety and progress invariants, real multithreaded stress, separate race detection where supported. |
| Floating point | Freeze absolute, relative or ULP bounds, rounding and special-value behavior. Test stability and compare against a trusted reference. |

## Stateful validation

Use reproducible [differential fuzzing](literature.md#correctness-and-testing).
Generate legal sequences on the same entity. For example, create a key,
update it, then expire it and verify absence against the model. Freeze
positive floors per critical event and seed. Count model preconditions,
triggers and checked outcomes on linked sequences separately. Only complete
sequences count. Inadequate generation or instrumentation is `INFRA`.
A known wrong candidate outcome or missing required transition is `FAIL`.

Compare contracted fields, order, drops, accumulated state and intermediate
extrema as relevant. Counts alone miss changed content. A post-timer state
digest can check deterministic arms but cannot detect transient errors.

### Event coverage and mutations

Default to a small set of behavioral anchors, one deliberate fault per risk
(lost update, boundary error, reordering), plus a positive control for each
required sanitizer. Avoid large static substitution lists. Before
retiring existing checks, demonstrate coverage of their historical faults
and obtain approval for the changed contract.

Require a passing unmodified control. Count `KILLED` only when the intended
check detects the injected fault. A surviving required anchor blocks landing.
Stale rules, mutation build failures, timeouts and infrastructure errors are
always `INFRA`, never `KILLED`, including in standalone scripts.

## LLVM validation

- **[Mull](literature.md#correctness-and-testing).** For compatible C/C++
  Clang/LLVM builds use incremental mutation before landing. Rust's LLVM
  backend does not imply native Mull support. Select mutations on
  lines in the candidate's `git diff` against its actual base. Verify the
  selection and review survivors for equivalent mutations. Keep checks on
  indirect callers and shared state even when the diff misses them.
- **[Alive2](literature.md#correctness-and-testing).** With compatible LLVM and supported operations, check bounded
  IR refinement from original to candidate for local scalar, bitwise or SIMD
  rewrites. Record input assumptions, loop unrolling bounds, overflow and
  floating-point flags.
  Check for newly introduced undefined behavior on defined inputs. Equivalence
  needs both directions. Treat unsupported IR and timeouts as inconclusive.
  Out-of-scope cases are also inconclusive. Retain applicable behavioral tests.

## Which check runs when

Apply the strongest matching coverage. Freeze the required suite by risk.

| Trigger | Required checks |
|---|---|
| Opening | Validate oracle, baseline controls, required anchors, applicable mutations and sanitizer controls. |
| Before timing | Build or load the target, run unit and differential checks, required event floors and oracle. Dry-run applicable mutation rules to detect stale ones. Check each arm's contracted behavior. |
| After confirmation, before landing | Test the exact tree uncached. Exercise affected anchors, mutations and risk checks including indirect callers and shared state. |
| Oracle, harness, representation or invariant changes | Rerun the full affected suite. Re-accept a changed measurement entry before using results. |
| Final acceptance and pre-merge | Run the entire applicable correctness, sanitizer and mutation plan uncached on the exact tree. |

For memory, lifetime, overflow, parsing or alignment risks run representative
inputs through ASan/UBSan or equivalents plus targeted boundary cases.
Use the concurrency checks above for every synchronization or handoff change.
Keep instrumented builds and mutant selection out of timing. Verify the
unmodified control even if several mutants share an artifact.

A sanitizer finding blocks landing. A repair gets a new ID and confirmation.
Never weaken the oracle for a candidate. Obtain authorization to change frozen
checks or timing boundaries. Port stale rules and recheck affected landings
if a missed fault or weakened check is discovered.

## Stacked candidates

Use parent comparisons only to guide exploration. To land a stack as one,
assign a new ID and screen, confirm and verify the complete diff against
the current landing. To land separate links, advance one at a time and
refresh each remaining candidate on the new base. See [branch pool](continuous-line.md#branch-pool).

## Tail diagnostics

A matched empty loop can reveal host jitter near the target quantile.
It cannot identify a cause or quantify the host share of product latency.
Check scheduler traces, interrupts, load and changes in event counts.
A shorter run can shift the fraction of interrupted operations across
a percentile boundary. Preserve the measured effect and qualify attribution.

## Worked example

A project might gate memory at `max(5% of baseline RSS, 1 MiB)` or target
frequent cancellations while guarding other workloads. These are example
contract choices.

Continuing the trading path of [working on a virtual machine](virtual-machine.md):

- The old threshold was the largest of four A/A differences: -112, +141, +18 and
  -9 ns gave a rounded threshold of 140 ns. A candidate that won 8 of 8 rounds by 124 +/- 22 ns was
  rejected.
- Under the rule above, 32 fresh rounds gave 133 +/- 18 ns, 32 of 32. It landed.
- The content check then failed two versions that had already landed. Batched
  bookkeeping had skipped the day's highest and lowest equity, which a drawdown
  limit reads, and a full queue silently dropped updates. The order count had
  matched every time. Both were repaired before the line went on.
- Four more candidates landed.
- The path went from 972 to 560 ns. An empty loop on the same core had a median
  of 0.8 us and a p99.9 of 5.5 us, which motivated a host-jitter investigation.
