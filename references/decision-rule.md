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

## What to use instead

For each round take `d = candidate - baseline`, with the order inside the round
randomized. Then

    interval = mean(d) +/- t(0.975, n-1) * sd(d) / sqrt(n)

narrows with the square root of the number of rounds.

| Stage | Rule | Starting point |
|---|---|---|
| Entry acceptance | A/A interval contains 0; a deliberate slowdown of the declared effect size is detected | same number of rounds as a confirmation |
| Screening | mean difference points the right way | 6 rounds |
| Confirmation | interval lies wholly on the faster side of 0 | rounds fixed from the A/A sd and the declared effect size |
| Guard, tails included | fails when its whole interval exceeds tolerance on the worse side | independently sized pairs during confirmation |

- Screening may be loose. A useless candidate costs one confirmation; a real one
  that is screened out is lost. Landing is decided on fresh data, so a loose
  screen does not weaken it.
- Confirm only the best-screened variant per hypothesis. Confirming several
  gives one idea several chances to land by luck.
- Declare each guard's tolerance. Use zero as the starting point for a
  non-target workload. Do **not** hardcode an automatic pass/fail cutoff for
  peak memory / RSS by default: measure and report peak RSS on every run so real
  space-time tradeoffs remain visible for review, and set a hard memory ceiling
  only when the project explicitly names a budget (with headroom well above OS
  page granularity). *Anti-example:* in `szse-orderbook` Line 4b, tightening the
  RSS guard to strict `cand <= base` (`0%` tolerance) killed 12 of 17 failed
  candidates on `+2 KB` to `+8 KB` (`+0.001%` to `+0.0039%`, 1-2 Windows 4 KB
  pages of allocator jitter), including confirmed latency wins (`-0.18` to
  `-0.50 ns`).
- Declare the smallest detectable effect for each resolution before any
  candidate data. It sets power and sample size only. Landing still uses the
  contracted interval rule.
- Fix the number of rounds from that effect and the largest `sd` seen across the
  acceptance sessions, not the most favorable one: about
  `(2.8 * sd / effect)^2` to detect it 80% of the time, plus two or three when n
  is small. Do not add rounds because a result came close.
- Report a rank-based estimate (Hodges-Lehmann) next to the mean. A large gap
  between them means an outlier round; find its cause before reading the
  interval.
- If the project has an earlier contract, start from its decision rule. Replacing
  it needs a written reason and the owner's agreement; a new project or a tight
  schedule is not a reason to improvise a weaker one.
- A miss is recorded as "not confirmed at this resolution", not "no effect".
- Report the interval next to the verdict, including for guards. A tail
  percentile with an interval of a microsecond cannot rule out a small
  regression; say so.
- Dropping the slowest 0.1% before averaging rarely helps. Noise usually moves a
  whole run, and pairing and more rounds address that. Check on A/A data before
  choosing such a metric, never after seeing a candidate.

## Workload targets and guards

Before screening, declare which cells must improve under one of two rules.
Use the same cells for screening and fresh confirmation.

- **All targets.** For a general change, every target cell must screen faster
  and confirm with its interval wholly on the faster side of zero.
- **Target subset plus guards.** For a change specific to a workload feature
  (e.g. frequent cancellations), name the subset and explain why it benefits.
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
  two 90%, about 80% together). A second confirmation attempt would create
  another chance at a false landing.

## Code layout variation

Layout spread measures how much timing changes across builds of the same
source with different code placement (e.g. link order or padding). A/A pairs
at one layout cannot estimate it. When gains approach that spread, limit Core
claims to the measured binaries. More pairs at one layout cannot isolate the
source effect. For attribution, use Paper/Audit with multiple independently
randomized layouts of both arms.

## Order candidates by how they save time

Write down what the candidate saves before measuring it.

- Less work - fewer lookups, allocations, conversions: rank by instructions
  saved. Counts under callgrind repeat to a small fraction of a percent.
- Less waiting - prefetch, cache-line ownership, locks, wakeups, system calls:
  go straight to timing. These may execute more instructions and still be
  faster, and callgrind models neither cache-line transfers between cores nor
  the kernel.

Instruction counts rank and explain. They never land a candidate.

## Compare what the program outputs, not how many outputs there are

A count of orders, rows or messages stays the same when their contents change.
Before opening a line, make a check mode of the harness that

- fixes the random seed, and makes the workload reach the state the changes
  touch (positions, several keys, oversized requests that get split);
- hashes every field of every output in order;
- compares accumulated state with a value computed independently;
- compares extremes as well as final values. Moving work to a background batch
  keeps the final value and loses the peaks inside a batch;
- counts anything dropped, and fails when it is not zero;
- checks the path that is timed. After the timer stops, the timed run computes a
  checksum of its final state, which must be equal across the checked run and
  every arm. Transient errors can cancel before the final hash, so keep
  the ordered output and intermediate checks too;
- is run on the original several times first, to learn which outputs are
  deterministic.

Show that it rejects deliberately broken builds. Keep a small set of behavioral
mutations, at least one for each kind of error the allowed changes risk, such as
a lost update, a wrong boundary or a reordered accumulation:

- the unbroken build passes first, or a rejection means nothing;
- every mutation is caught. One that no longer applies to the code is stale, and
  a stale mutation fails the check until it is ported;
- one further fault, such as an out-of-bounds read, is caught by the sanitizer
  build, which shows that the sanitizers are on;
- rerun the relevant checks whenever a patch changes the code or behavior
  they cover, according to the table below;
- a mutant that does not compile, or a run that broke for a reason of its own, is
  reported separately and never counted as caught.

Rerun the check on versions that landed under a weaker one: they are not exempt.

## Which check runs when

| Trigger | Required checks |
|---|---|
| Opening | Full mutation suite against the passing baseline, including a sanitizer positive control. |
| Before timing each candidate | Build, unit tests, applicable fuzz cases and replay with the output oracle. Check the post-timer hash on every measured arm. |
| Ordinary edit after confirmation, before landing | Check all mutation rules for applicability and run mutants for affected invariants, including indirect callers and shared state. |
| Oracle, harness, representation or invariant change | Run the full affected mutation suite. Re-accept any changed measurement entry before using its results. |
| Final acceptance and pre-merge | Full uncached correctness, sanitizer and mutation suites on the exact tree. |

Apply the strongest matching coverage. Changes to frozen checks or the
measurement boundary require separate authorization. Never relax the oracle
for a candidate. Port stale rules and recheck all affected prior landings
when a missed fault or weakened check is discovered.

**Sanitizers.** Run once after confirmation on the exact tree before landing.
Use a quick representative subset only for edits with no memory, arithmetic,
parsing or concurrency risk. Consider indirect effects too.

- Indexing arithmetic, integer overflow, parsing, raw buffers, aliasing,
  alignment or lifetime changes require full representative replay (a full
  day for day-based workloads), ASan/UBSan or equivalents, and targeted
  boundary tests for behavior the tools cannot detect.
- Concurrent code requires concurrent tests and a separate TSan build or
  equivalent, including changes to synchronization, ordering or handoff.
  Run the full representative replay and exercise real threads under load.
  This applies in every mode.

A sanitizer report blocks landing. A repair is a new candidate requiring
fresh confirmation. Never cache a landing or final correctness verdict.

For larger suites, compile mutants into one build under a macro such as
`-DENABLE_MUTANTS` and select one at runtime. The build must pass with no
mutant selected. Keep the macro out of every timed build.

## Stacked candidates

Independent candidates can be measured as a chain, each against the one before
it in the same rounds. When one link does not land, every later link was measured
on a base that will not exist: rebuild it on the landed version and confirm it
again with fresh data.

## A tail percentile can be the machine

Run a fixed loop with no product code, of about the same length, on the same
core. If its p99.9 sits the same distance above its median, that distance belongs
to the host, typically the timer interrupt. A kernel ticking 1000 times a second
interrupts about 1 in 1000 operations of one microsecond, which is exactly the
p99.9 rank.

This also makes the percentile move on its own. Faster code finishes the same
number of operations sooner, fewer of them are interrupted, and p99.9 drops out
of the interrupted group. Do not credit all of that drop to the code.

## Worked example

Continuing the trading path of [working on a virtual machine](virtual-machine.md):

- The old threshold was the largest of four A/A differences: -112, +141, +18 and
  -9 ns gave 140 ns. A candidate that won 8 of 8 rounds by 124 +/- 22 ns was
  rejected.
- Under the rule above, 32 fresh rounds gave 133 +/- 18 ns, 32 of 32. It landed.
- The content check then failed two versions that had already landed. Batched
  bookkeeping had skipped the day's highest and lowest equity, which a drawdown
  limit reads, and a full queue silently dropped updates. The order count had
  matched every time. Both were repaired before the line went on.
- Four more candidates landed.
- The path went from 972 to 560 ns. An empty loop on the same core had a median
  of 0.8 us and a p99.9 of 5.5 us, so most of the remaining tail was the host.
