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
| Entry acceptance | A/A interval contains 0; a deliberate slowdown of about the smallest effect that matters is detected | same number of rounds as a confirmation |
| Screening | mean difference points the right way | 6 rounds |
| Confirmation | interval excludes 0 and the mean reaches the minimum effect | 16 to 32 fresh rounds |
| Tail guard | fails only when its whole interval is on the worse side | same runs |
| Second workload | its interval is not wholly on the worse side | 6 rounds |

- Screening may be loose. A useless candidate costs one confirmation; a real one
  that is screened out is lost. Landing is decided on fresh data, so a loose
  screen does not weaken it.
- Set the minimum effect from what the change is worth in complexity, not from
  the noise. Without it, enough rounds will land any trivial gain.
- Fix the number of rounds from the sd of the A/A run before the first
  candidate. For a given half width, `n` is about `(2 * sd / half_width)^2`; to
  detect a true effect 80% of the time, about `(2.8 * sd / effect)^2`, plus two
  or three when n is small. Do not add rounds because a result came close.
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
- is run on the original several times first, to learn which outputs are
  deterministic.

Show that it rejects a deliberately broken build. Rerun it on versions that
landed under a weaker check: they are not exempt.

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
- Four more candidates landed, with a minimum effect of 30 ns. Two were real but
  small, 22 +/- 12 and 27 +/- 11 ns, and were left out.
- The path went from 972 to 560 ns. An empty loop on the same core had a median
  of 0.8 us and a p99.9 of 5.5 us, so most of the remaining tail was the host.
