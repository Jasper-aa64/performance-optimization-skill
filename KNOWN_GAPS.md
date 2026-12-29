# Known gaps

## Implemented in vNext-lite

These are workflow rules and templates. Each project's runner supplies the
measurement and enforcement mechanisms.

1. [Complete-key timing reuse](references/continuous-line.md#timing-reuse)
   and [C/D confounding checks](references/floors.md#confounding-and-stopping).
   Line 3 spent about 13% of its budget re-timing test-only edits.
2. [Adaptive L0-L3 diagnosis](SKILL.md#choose-the-diagnostic-path) with
   Roofline, TMA and on-demand probes.
3. [Low-latency checks](references/low-latency.md) for pacing, cold caches,
   code size, slow paths, tails and cross-core handoff.

## Open research

4. **Code layout and line-wide inference** (tracked in `promotion-gate-audit`).
   Quantify layout-induced bias across randomized builds of both arms and
   model false landings over adaptive lines. Paper/Audit mode requires a plan
   for both. The routine gate makes no line-wide guarantee.
5. **Continuous vs. rotated sessions.** Compare matched workloads, starting
   revisions, model settings, budgets and runner versions. Track hypotheses
   per hour, context costs, recovery errors and independently reproduced gains.
   Line 3 alone cannot isolate the effect of session rotation.
