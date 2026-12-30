# Evidence checklist

Use only the sections needed for the current task. Missing evidence changes the
claim or next action; it is not an invitation to launch unrelated collection.

## Give the agent useful visibility

- Source: actual hot function plus its callers and relevant invariants.
- Workload: fixture, input size, concurrency, cache state and metric boundary,
  and how it differs from the production workload.
- Build and runtime manifests for the named target and each actual arm.
- Profile: real path, time, sampled event, symbols, non-empty artifact and
  capability status. Separate on-CPU evidence from off-CPU wait attribution;
  ordinary on-CPU samples do not explain where blocked time was spent.
- Generated code where applicable, from the hot symbol or JIT tier that ran.
  Unrelated builds can suggest hypotheses only.
- CPU: model/core type, ISA support, VM/container status and pinning where known.
  CPU-specific false dependencies must be checked for that microarchitecture;
  seeing POPCNT or a dependency chain alone does not establish a bottleneck.
- Benchmark: paired raw observations and correctness checks, separately from
  instrumented profiling. Missing hardware counters are unknown, not zero misses.

## Artifact identity

Verify what actually launched against the build record. Include inputs,
source revision and patch digest, dependency versions, effective configuration
and environment. Combine layers when a target spans several rows.

| Target | Record per build and arm |
|---|---|
| Native | Toolchain, actual flags, LTO/PGO, full executable SHA-256 and loaded library identities |
| Script | Source or package hashes, interpreter version and flags, dependency lock and resolved modules |
| JIT | Bytecode or bundle digest, runtime, compilation tier, profile, warmup and recompilation state |
| Container | Immutable image digest and platform, entrypoint, overrides, mounts and external dependencies |

Adapters supply a complete manifest. [Group identical content](decision-rule.md#code-layout-variation)
by digest but preserve every run, placement, deviation and cost.
Missing identity prevents timing reuse. Distinct hashes cannot prove
independent layouts or validate execution.

## Layout evidence

For [build experiments](decision-rule.md#build-and-layout-optimization)
retain both arm manifests, link maps, order or padding seeds, hot symbol
addresses and sizes, alignment, cold splits and disassembly where available.
Record profile provenance, training and acceptance partitions, tool versions,
frontend counters with validity checks and secondary workload results.
Compare actual placement across builds before claiming layout diversity.

## Profiling and local screens

Summarize the [profile](literature.md#profiling-and-search) with the hot
function, share and denominator, suspected cost, instruction delta and inlining changes where
available. Link the raw profile. Check call sites with a matching symbol
reader and disassembler (e.g. `nm`/`objdump`, LLVM equivalents or JIT dumps).

Use a function microbenchmark or [instrument changed lines](literature.md#profiling-and-search)
to rank variants. Keep the contracted workload screen. Only fresh pairs of
complete targets without diagnostic instrumentation can confirm a gain or clear timing guards.

## Form hypotheses from evidence

Enter from either end. Source entry reads the hot function, its invariants and
callers first. Profile entry starts from samples or wait attribution and walks
back to source. Either way, each candidate hypothesis states three things:

1. Applicability premise - which call pattern, data shape, allocation path or
   CPU this change actually hits.
2. Semantics at risk - what behavior, order, boundary or resource ownership
   could change.
3. Verification - the correctness check and the measurement that would confirm
   or refute it.

Prefer removable work, algorithmic/data-layout costs and waits supported by
evidence. Drill into spills, port pressure or instruction-specific quirks only
when the hotspot and the target CPU justify it. Read CPU/architecture-specific
anti-pattern references on demand when the evidence actually points there -
never as a full manual sweep before looking at data. This is a preference, not
a fixed sequence that forces every task to run every profiler.

## Candidate record

Record project/commit, actual patch hash, the base version it was built on and
measured against, target/workload/build identity and build configuration,
host state, hypothesis, the hotspot's share of the end-to-end metric, allowed
changes, generation provenance if applicable, metric contract, policy
source/version, ordered arm plan, correctness result with the sanitizer builds
that ran, guard metrics, raw samples, actual costs, deviations and output paths. Preserve unknown historical compiler/model values.

Moving initialization, caching or cleanup outside the window needs a total-work
accounting. Batch elapsed is not request p99. A change in CPU usage with flat wall
time is a resource result, not automatically a latency win.

Keep all known rows and their provenance. Same patch across sessions is a repeat
measurement, not a new optimization discovery. Missing files do not silently
shrink denominators. Check original sample order and units, including numeric
strings and any recorded normalization; do not overwrite raw evidence.

## Baseline defects

Reproduce a suspected pre-existing defect on the untouched baseline. Log
the revision, input, expected and actual behavior and affected scope in
the ledger or gap list. Keep the baseline frozen and propose a separate fix.
If the defect compromises the oracle, workload or timing, stop affected
comparisons until a corrected baseline is authorized and revalidated.

## Interpreting uncertainty

- A wide interval is evidence of limited resolution in that observation, not a
  universal detection floor. Cross-session estimate differences are observations,
  not automatically a causal environmental effect.
- Record independent reference/replication cost separately from decision cost.
- Hash equality establishes the specified content relation, not prior freezing,
  trustworthy execution, independence, or statistical validity by itself.

### Audit example

In the supplemental paper, `REAL` denotes a code change without certifying
benefit. A `constructed-null` certificate covers only its stated construction.
The measurement can remain indeterminate. A threshold such as `0.5%` belongs
to that experiment and requires separate justification elsewhere.

## Compact handoff example

Use the user's language and real evidence links. For example, “The candidate
passed the oracle but its interval spans zero. The budget is exhausted.
See the run ledger for samples and the unresolved guard. No changes were
published.” Distinguish local, remote and PR status. Disclose invalid runs,
missing evidence and blocked generation. Fixture tests validate tooling only.
