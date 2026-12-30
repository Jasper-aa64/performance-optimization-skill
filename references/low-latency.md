# Low-latency checks

Opt in for latency-sensitive work. Require the relevant checks before claiming
production low latency, tail improvement or cross-core performance. Record
unavailable evidence and limit conclusions to the paths actually measured.

## Arrival pattern and code size

- For message-driven paths compare uninstrumented back-to-back replay
  with recorded arrival gaps and bursts at the declared load. Pacing can reduce
  cross-message out-of-order overlap. Record offered and completed counts,
  lateness, queue depth and drops. Keep scheduled arrivals independent of
  completion so stalls do not suppress offered load.
- Reproduce idle gaps and cold starts separately. Declare the cache reset or
  eviction procedure and verify both arms start alike. An idle gap alone
  does not establish a cold cache.
- Where generated code is available, compare hot-symbol sizes in both arms. Inspect
  inlining and layout when growth coincides with a paced regression.

## Slow paths and tails

Exercise applicable rare paths such as recovery, saturation or boundary input. Keep forced cases separate from the representative mix.
Use instrumented traces to locate delays. Keep probes out of fast-path timing.

Define the latency boundary, clock, percentile estimator and tolerances before
screening. For scheduled traffic include queueing from planned arrival.
Check clock overhead and host jitter with a matched control. For each arm,
collect enough events per run to populate the tail and report counts above
each quantile. Compare the declared run-level quantiles (e.g. P99 or P99.9) with
[independently calibrated guards](decision-rule.md#fast-and-fine-resolution).
Report intervals. If the data cannot resolve the tolerance, leave the claim
unresolved.

## Cross-core handoff contract

Apply this example to cross-core queues such as SPSC. A single-thread run
cannot validate the handoff. Adapt roles and invariants for other topologies.

| Field | Record before timing |
|---|---|
| Topology | Producer and consumer CPU IDs, SMT siblings, shared cache, NUMA nodes, memory placement, isolation and observed affinity. Pin both ends for a fixed-placement claim. |
| Traffic | Queue capacity, payload, burst distribution, offered rate, backpressure and retry policy. |
| Correctness | Sequence and payload parity, drops, duplicates, ordering and wraparound under contention. Run TSan or equivalent separately from timing. |
| Timing | Enqueue and receive boundaries, cross-core clock consistency, throughput, paired latency guards and per-core CPU cost. |
| Diagnosis | Use `perf c2c` where supported to locate shared cache lines. Correlate ownership transfers with the queue layout. Keep profiling separate from verdict runs. |
