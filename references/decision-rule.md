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
| Guard, tails included | fails only when its whole interval is beyond its tolerance on the worse side | same runs |
| Second workload | its interval is not wholly beyond its tolerance on the worse side | 6 rounds |

- Screening may be loose. A useless candidate costs one confirmation; a real one
  that is screened out is lost. Landing is decided on fresh data, so a loose
  screen does not weaken it.
- Name the target workloads before screening. At most one variant per hypothesis
  enters confirmation, the best-screened one: confirming several variants gives
  one idea several chances to land by luck.
- A tolerance is the one the contract gives that guard, and 0 when it names none
  for a second workload. A guard read as a single value, such as peak memory, is
  compared with its tolerance directly.
- Declare, before the first candidate, the smallest effect the line wants to
  detect. It sets the number of rounds and nothing else: it is not a landing
  threshold.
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
- A landing smaller than the measured layout spread is reported as faster for
  this binary, not attributed to the source change. The layout spread is how far
  the time moves between builds of the same source that differ only in code
  placement, such as link order or padding; more runs of one binary do not
  reduce it.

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
  two 90%, about 80% together), or authorize one rerun in the contract. A rerun is
  judged on its own fresh data, and for a confirmation it is a second chance at
  a false landing, so say so in the report.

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
  every arm. Otherwise the check may cover code the timer never ran;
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
- the set runs again for each landing, in the tiers below, because the landed
  patch may have moved the code a mutation targets;
- a mutant that does not compile, or a run that broke for a reason of its own, is
  reported separately and never counted as caught.

Rerun the check on versions that landed under a weaker one: they are not exempt.

## Which check runs when

In a continuous line, cheap checks run early and often; expensive ones run once,
on the tree that matters.

| Gate | Checks |
|---|---|
| Before any timing | build, unit tests, replay or output check |
| After `confirm` passes, before `land` | sanitizers once, on the exact tree to be landed; then the mutation tier |
| Every 3rd landing, and before the final re-measure | the full mutation suite, uncached |

- Sanitizers say nothing about speed, so running them on a candidate that then
  fails its screen or confirmation is wasted. They keep their veto: a report ends
  the candidate however fast it is, and the repaired patch is a new candidate
  with fresh timing. If the tree changes after they ran, they run again.
- The mutation tier of one landing is a dry check that every rule still applies
  to the code (0 stale), then the mutants of the files the patch modified plus a
  fixed set for the core invariants. Name that set in the contract.
- The full suite catches what the tier missed. When it fails, the landings since
  the last full run are in doubt too: check each again with the repaired check.
- Do not store a `PASS` to skip a later run. Moving the sanitizers should remove
  most duplicates. If some persist, a stored result is safe only when its key
  covers every input: all source and test data, new untracked files included,
  the toolchain, flags, environment and the check scripts. Landing and checkpoint
  gates run uncached regardless.
- For a larger suite, compile all mutants into one build (mutant schemata, for
  example under `-DENABLE_MUTANTS`) and select one at run time, so that the suite
  costs one build instead of one per mutant. With no mutant selected that build
  must pass, and the macro must be absent from every timed build.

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
