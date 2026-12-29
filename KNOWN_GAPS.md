# Known gaps

## Implemented in PerfHone 0.0

These are workflow rules and templates. Each project's runner supplies the
measurement and enforcement mechanisms.

1. [Complete-key timing reuse](references/continuous-line.md#timing-reuse)
   and [C/D confounding checks](references/floors.md#confounding-and-stopping).
   Line 3 spent about 13% of its budget re-timing test-only edits.
2. [Adaptive L0-L3 diagnosis](SKILL.md#choose-the-diagnostic-path) with
   Roofline, TMA and on-demand probes.
3. [Low-latency checks](references/low-latency.md) for pacing, cold caches,
   code size, slow paths, tails and cross-core handoff.
4. Line 4 stopped after eight misses at 470/2,760 runs (17%). H3 and H8
   each passed on only one sparse target. [Predeclare targets and guards](references/decision-rule.md#workload-targets-and-guards),
   [size N for exploration](references/continuous-line.md#opening-authorization)
   and flag profiles that include setup or post-timer checks.
5. **Pre-screen mutation dry-run, inline hints, and no default RSS kill-switch.**
   Dry-run all mutation rules before spending timing budget (classifying stale
   rules as `INFRA`), inspect `nm -C` / `objdump -dC` hot call sites when
   needed, and report Peak RSS instead of hardcoding a default pass/fail RSS
   gate (Line 4b's zero-tolerance RSS gate false-killed 12 of 17 failed
   candidates on `+2` to `+8 KB` OS page jitter).

## Open research

6. **Code layout and line-wide inference** (tracked in `promotion-gate-audit`).
   Quantify layout-induced bias across randomized builds of both arms and
   model false landings over adaptive lines. Paper/Audit mode requires a plan
   for both. The routine gate makes no line-wide guarantee. Line 4's A/A
   pairs cannot estimate [layout spread](references/decision-rule.md#code-layout-variation).
7. **Continuous vs. rotated sessions.** Compare matched workloads, starting
   revisions, model settings, budgets and runner versions. Track hypotheses
   per hour, context costs, recovery errors and independently reproduced gains.
   Line 3 alone cannot isolate the effect of session rotation.
8. **Lightweight mutation & event-hit thresholds.** Add fixed-seed business
   event-hit thresholds (separating independent trigger condition, action, and
   state assertion) to fuzzers, and benchmark a small set of core behavioral
   anchors plus mechanical diff-level mutations against historical gaps
   (e.g. H4/H5/H8/H19) before retiring full static mutation lists. Also ensure
   standalone mutation scripts never misclassify infrastructure/timeout exits
   as killed mutants.
