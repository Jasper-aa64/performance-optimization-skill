# Two floors

Use the compute probe `C` and data probe `D` on demand when counters are
unavailable or a diagnosis needs a controlled comparison. Both use the
accepted measurement entry. Neither is a strict physical lower bound.

Use only when compute and memory access can be separated while preserving
the relevant work and dependencies. Skip these probes for inseparable paths,
I/O or scheduling bottlenecks. Never require them to open or close a line.

## Build them

- Compute floor: the same code path and the same work per item, with the data
  shrunk to fit in cache. Keep the items of one unit of work distinct - for
  example map the k-th item of a unit onto slot k of a small table - and keep
  the table small enough to stay cached. A plain modulo by a small count can put
  two items of one unit on the same record; the later one then waits for the
  earlier one's store, a dependency the real program does not have, and the
  floor comes out high. Outputs may change, so verify that
  the work per item is unchanged: trip counts, calls, the path taken.
- Data floor: the computation removed and the memory accesses kept: same
  addresses, same order, each loaded value folded into a checksum that is
  written out so the compiler cannot drop the loads, and the program's stores
  kept as well (store something cheap, such as the running checksum), because a
  dirty line costs a write-back when it leaves the cache. Check in the assembly
  that the loads and stores remain.

Build both from the version being measured, outside the candidate line, with the
same target configuration, placement and metric boundary. They are instruments: never
candidates, never landed, never on the chart. Record how each was built, its
build hash and its result; their runs count in the budget.

If the probes are valid, compare them with the real version in matched
blocks using the [chosen design](decision-rule.md#pairing-strategy).
Calibrate enough replicates for each distance and report intervals.
Do not combine unrelated sessions.

## When to measure them in a continuous line

No opening measurement is required. Measure only when it would change the
next hypothesis, explain a loss or support a contracted floor-based stop.
Interleave a short A/A of the same version to assess current noise. Changes
in layout, bytes touched or cores invalidate earlier estimates. Always identify
the version measured.

### Confounding and stopping

- Shrinking the working set can make branch history repeat. Easier prediction
  can understate `C` even with unchanged trip counts. Compare branch outcomes
  or vary the input sequence while keeping the data resident.
- Removing computation can break address dependencies and increase memory-level
  parallelism, understating `D`. Check the dependency chain and how many
  loads can overlap.

Disable floor-based stopping whenever either assumption is doubtful, the
design can change, or the measurements are stale or imprecise. Use the
budget and consecutive-miss rules instead.

## Read them

With T the real time, C the compute floor and D the data floor, judged against
the noise from the A/A check:

| Reading | Meaning |
|---|---|
| C well below T, D close to T | Investigate data movement, dependent loads and memory-level parallelism. |
| C close to T, D well below T | Investigate computation and control flow. |
| T close to C + D | Check whether computation and memory waits could overlap more. |
| C + D well below T | Check synchronization, timing boundaries, rare paths and lost dependencies in the probes. |

Treat these as hypotheses. Report distances to `max(C, D)` only for the
tested design and state which allowed changes could move the reference.

## Stage probes

Timestamps around the stages of one unit of work - a handoff between threads, a
wait, one pass - in an instrumented build show where the time goes inside T.
They follow the floors' rules: built from the version being measured, run as
instruments, never candidates, their runs counted in the budget. Use them to
say why a candidate lost before its direction is marked closed.
