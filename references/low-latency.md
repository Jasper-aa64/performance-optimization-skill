# Low-latency checks

Opt in for latency-sensitive work. Require the relevant checks before claiming
production low latency, tail improvement or cross-core performance. Record
unavailable evidence and limit conclusions to the paths actually measured.

## Arrival pattern and code size

- Keep the uninstrumented fast-path baseline. Compare back-to-back replay
  with recorded arrival gaps and bursts at the declared load. Pacing breaks
  cross-message out-of-order overlap. Record offered and completed counts,
  lateness, queue depth and drops. Keep scheduled arrivals independent of
  completion so stalls do not suppress offered load.
- Reproduce idle gaps and cold starts separately. Declare the cache reset or
  eviction procedure and verify both arms start alike. An idle gap alone
  does not establish a cold cache.
- Record hot-symbol sizes in bytes from both release binaries. Inspect
  inlining and layout when growth coincides with a paced regression.

## Slow paths and tails

Replay rare paths deliberately, including loss recovery, full queues and
boundary inputs. Keep forced cases separate from the representative mix.
Use instrumented traces to locate delays. Keep probes out of fast-path timing.

Define the latency boundary, clock, percentile estimator and tolerances before
screening. For end-to-end latency include queueing from scheduled arrival.
Check clock overhead and host jitter with a matched control. For each arm,
collect enough events per run to populate the tail and report counts above
each quantile. Compare paired run-level P99 and P99.9 estimates with
[independently calibrated guards](decision-rule.md#fast-and-fine-resolution).
Report intervals. If the data cannot resolve the tolerance, leave the claim
unresolved.

## Cross-core handoff contract

Single-thread replay cannot validate cross-core SPSC or IPC performance.
Fill in these fields for each tested placement.

| Field | Record before timing |
|---|---|
| Topology | Producer and consumer CPU IDs, SMT siblings, shared cache, NUMA nodes, memory placement, isolation and observed affinity. Pin both ends. |
| Traffic | Queue capacity, payload, burst distribution, offered rate, backpressure and retry policy. |
| Correctness | Sequence and payload parity, drops, duplicates, ordering and wraparound under contention. Run TSan or equivalent separately from timing. |
| Timing | Enqueue and receive boundaries, cross-core clock consistency, throughput, paired latency guards and per-core CPU cost. |
| Diagnosis | Use `perf c2c` where supported to locate shared cache lines. Correlate ownership transfers with the queue layout. Keep profiling separate from verdict runs. |
