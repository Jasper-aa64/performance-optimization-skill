---
name: performance-optimization
description: Diagnose code-performance bottlenecks, develop bounded optimization patches, or evaluate existing patches using the project's performance harness and reproducible evidence. Use for agent-managed performance optimization (one candidate, or a continuous line that keeps landing confirmed patches under one opening authorization), profiling-guided C/C++ work, performance-patch evaluation, and the final convergence chart of an optimization line; not general refactoring, financial trading advice, or training a new statistical judge.
---

# Performance optimization

Guide the agent; reuse the harness. This skill does not implement a statistical
judge, certify a universal error bound, or grant permission to publish changes.

## Choose the requested scope

| Request | Work permitted within the request |
|---|---|
| Diagnose / explain a bottleneck | Read source and existing evidence; explain hypotheses. Do not edit target code or launch builds/profiling unless that execution is in scope. |
| Optimize | Establish a bounded experiment, then generate and evaluate a scoped patch. Confirm the patch-generating model before generation. |
| Optimize continuously | One line under one opening authorization: each confirmed candidate lands and becomes the baseline for the next, until a stop rule written in advance fires. See *Run a continuous line*. |
| Evaluate an existing patch | Preserve patch identity; use existing evidence or the authorized measurement plan. Do not generate a replacement patch. |

For ambiguous "make it faster" requests, start with read-only discovery and a
concrete plan. Ask only for choices that materially affect scope, budget, or
authority. Do not make the user reapprove each ordinary command in an already
authorized bounded run.

## Choose the diagnostic path

The symptom class selects the first evidence; it is a routing aid, not a
mandatory tool run. Source reading and runtime evidence are complementary.
perf/PMU is one option, never a requirement for every project: projects without
a PMU adapter use their own runtime evidence (logs, counters, traces, service
statistics). A missing capability is recorded and reported, not forced. If the
development host is a virtual machine, read
[working on a virtual machine](references/virtual-machine.md) before choosing tools.

| Symptom | First look | Next evidence to obtain |
|---|---|---|
| CPU hot: on-CPU samples concentrate in few symbols | Hot function source, callers, invariants | Sampled profile of the real workload; assembly of the actual built binary with compiler/flags/CPU |
| Waiting / I/O: wall time far above on-CPU time, flat samples | Where the task blocks or polls; the metric boundary | Off-CPU/wait attribution from the project's tracing, events or service statistics |
| Lock contention | Contended lock paths, hold/waiter counts available in runtime tooling | Wait chain and the sharing structure in source |
| Scalability: throughput stops improving with more cores/workers | Sharing, queueing and cross-core traffic in the design | Throughput-vs-resource curve; whether the metric counts parallel work honestly |
| Measurement itself unreliable: noise dominates, counters missing or zero, unstable runs | The harness, configuration, host and recordkeeping | Fix the measurement setup before optimizing code; missing events are unknown, not zero cost |

A read-only diagnosis may use any of the above without launching builds or
profiling; those run only when execution is in scope.

With no runtime evidence yet, the code-reading stage can only list hypotheses
by cost type (work, waits, contention, scale limits). After authorization, the
first measurement is a low-cost discrimination pass - per-stage wall vs CPU
time, wait or lock counts, queue depths - before choosing profiling tools.

### Where to read next

How-to detail lives in the user's blog; this skill only routes to it. Read a
target only when its condition holds, never the whole blog. Paths are relative
to `<blog-root>`, the local clone of
https://github.com/Jasper-aa64/Jasper-aa64.github.io. Headings carry explicit
`{#id}` anchors, so grep the id; English pages are `*.md`, Chinese twins
`*.zh.md`, and the same anchors work on https://jasper-aa64.github.io. The perf
special is `content/posts/low-latency-perf-profiling.md`; the bottleneck
reference is `content/ref/bottlenecks.md`.

| In hand | Read next |
|---|---|
| perf chosen, nothing measured yet | perf special `{#commands}`, `{#before}`; probe counters first (`{#demo-probe}`): `<not supported>` or 0 means unavailable, so sample with `cpu-clock` and use annotate (`{#events}`) |
| Report shows bare addresses | `{#symbols}`: stripped binary, or a path under `/tmp/perf-` that perf before 6.11 reads as a JIT map |
| perf stat output | `{#stat-ratios}` |
| perf report output | `{#report-lines}`; annotate any function with >= 20% of samples, then `{#annotate-scan}` (samples often land one instruction after the slow one) |
| The development host is a virtual machine, or the counter probe failed | [working on a virtual machine](references/virtual-machine.md): which counters to distrust, and how sampled time, callgrind instruction counts and `strace` together replace IPC and miss rates |
| One machine can count but not time, or time but not count | [splitting the work across machines](references/splitting-machines.md): which machine takes which job, and the checks before a small difference counts |
| No hardware counters, and loads dominate annotate or the time may be waiting for memory | [the two floors](references/floors.md), in place of the IPC and miss-rate readings that `{#stat-ratios}` and annotate check 6 ask for |
| Threads contend, or throughput stops scaling with cores | `{#c2c}`, `{#scaling}` |
| A profile or source signal | `grep -rH "^signal:" --include="*.md" --exclude="*.zh.md" <blog-root>/content/bottlenecks` (one line per card; rendered as `{#lookup}`), then read only the matching card `content/bottlenecks/<id>.md`; if none matches, check the symptom table for missed evidence, then propose an evidence-backed hypothesis directly (`card=none`) |
| Writing new code | bottleneck reference `{#new-code}`, `{#isa-dispatch}` |
| A long fix such as SIMD widening | the card's `source:` file, plus its `-impl.md` sibling if any, in intel/intel-performance-skills at commit 3e33aec |
| Why a bottleneck costs time | the posts the card links to |
| Patch builds and passes correctness | this skill's sections on the experiment contract, screening and confirmation, and interpretation, plus [the evidence checklist](references/evidence.md) |
| A confirmed candidate is about to be pushed or merged | *Before landing, and after* below |
| Writing the screening or confirmation rule, or a small effect that won every round but failed | [the decision rule](references/decision-rule.md) |
| Opening or resuming a continuous line | *Run a continuous line* below, then [the continuous-line rules](references/continuous-line.md) for the authorization, ledger and resuming |
| Building the runner of a line, or its output floods the context | [the continuous-line rules](references/continuous-line.md), *One runner* and *Hooks against bypass* |
| The line has converged, or a continuous line's stop rule fired | [the convergence chart rules](references/convergence.md); render with `scripts/render_convergence_chart.py` |

Once a signal matches a card, read the card before editing; do not fix from
memory. When no card matches, an uncarded hypothesis may still proceed under the
same evidence checklist, correctness gate and fresh confirmation (record
`card=none` in the candidate's record): cards accelerate known patterns and never
block project-specific or novel optimizations. A card's verify items are
self-checks; promotion still follows the contract and fresh confirmation here.
During post-line review, distill any recurring general pattern that landed
without a card into a new card file (leaving project-specific tricks in the
project's own docs); route through the lookup rather than to individual cards.

## Discover before invoking

1. Identify the target repository separately from the harness repository. Read
   their applicable instructions and current status. Do not clean user changes.
2. Locate the actual runner, evaluator, configuration, correctness checks and
   evidence schema. Inspect code before invoking an unfamiliar entrypoint:
   `--dry-run` can write synthetic results and `--help` need not be side-effect-free.
3. Read the project's own adapter if it has one: the note, usually linked from
   its AGENTS.md, that lists the harness entrypoints and their boundaries, locks,
   verdict labels and known traps, sometimes with a read-only inventory helper.
   A clean inventory or green helper means the local files were read, not that
   execution, remote readiness, provenance or promotion is approved. Without an
   adapter, inventory the entrypoints read-only from their source.

## Project adaptation boundary

This skill is generic. Before executing any harness step, identify at minimum:
the metric and units, workload/fixture identity, correctness gate, execution
environment, agreed budget, where raw evidence lands, per-sample run identity
(which build, which arm), and how each run returns to the same initial state.
The project supplies every value; none of them may default to a historical
number from another project.

A new measurement entry must pass acceptance before its numbers support any
conclusion: run the same build as both arms repeatedly and check the noise
level with no systematic arm difference; make the state reset reproducible;
make the correctness criterion catch known errors of the kinds the allowed
changes risk - a lost or duplicated update, a reordered floating-point
accumulation - and check that it covers every output the contract names; show
that the checked path is the timed path, by a checksum of the final state taken
after the timer stops and equal across the checked run and every arm; and
keep the raw records complete with correct units; and read each arm's actual
build configuration from the build system's own record (its cache, the compile
commands, switches recorded in the binary), not from documentation, and check
it matches the contract. A property the criterion cannot see is recorded as a gap and checked by reading each landed patch. A
failed acceptance is handled as "measurement itself unreliable".

The known errors are kept as a set of behavioral mutation checks and run again
for each landing: the unbroken version passes first, every mutation is caught,
one that no longer applies to the code fails the check, and one more fault is
caught by the sanitizer build. A landing runs the stale check on all of them and
the mutants of what it modified; the full set runs every third landing and before
the final re-measure. Details are in
[the decision rule](references/decision-rule.md#which-check-runs-when).

Each project's adapter carries its own commands, thresholds and verdict labels.
Do not carry one project's commands, historical budgets or labels into
another - a different service, language or repository. Use the project's actual
schema. Without an adapter, execution may proceed only when the user's
authorization hands over a frozen baseline package - target build, workload,
metric with units and correctness gate - together with the host and budget.
Then build the pairing, the A/A check and the sample-size conversion yourself,
and let no number count until the acceptance above passes. With neither, stop
before execution and state the gap; read-only diagnosis may continue.

## Establish the experiment contract

Before any new build, benchmark or profiling run, record the target revision and
workspace changes, workload/fixture identity, metric and units, allowed changes,
correctness checks, evaluator version/policy source, execution host, result path,
candidate/run/time limits and stop conditions. Include warmup, reference runs,
replication, failures and retries in the budget; distinguish pairs from arm runs.
Use an agreed budget, not a copied historical 30-minute or 0.5% default.

Also record, before the first run:

- Build configuration: compiler and version, optimization level and every
  flag, build type, LTO/PGO, sanitizers. It matches the build that runs in
  production, or a target the user names. When nobody knows how production is
  built, ask or record the gap; never take the repository's default as the
  answer. A debug, unoptimized or sanitizer build measures nothing: its runs
  count for correctness only.
- Workload distance: how the fixture differs from the production workload -
  data shape and mix, rates and bursts, concurrency, cache and page state,
  connection and failure behavior. A synthetic fixture is fine for screening;
  the differences decide what the real-workload check before landing must
  cover. State the distance separately for each major cost of the program; a
  fixture can be closer to production on one dimension and further on another,
  so do not call it 'closer' overall.
- Host state: CPU model, frequency policy and turbo, pinning and isolated
  cores, other load and how it is kept out (a lock, a quiet window), huge
  pages, NUMA placement, warmup. Record what was observed, not what was
  intended. A setting changed for the run is restored afterwards, and both
  values are written down.
- Guard metrics: what must not get worse while the target metric improves -
  resident and peak memory, startup or ready time, CPU used by other threads
  and processes, throughput, the other tail of the distribution - each with a
  tolerance. A guard without a tolerance is reported, not judged.

Missing metric targets need not block read-only diagnosis. They do block claims
that an unspecified target was met. Missing executables, occupied locks or broken
recordkeeping block affected execution; never invent a repaired historical ledger.

For a new AI patch, obtain explicit user confirmation of model and reasoning
effort for this batch. Reconfirm on a new batch or model change; in a continuous
line the opening authorization is that confirmation for every candidate, and
only a change of model, effort or backend needs a new one. Check the actual
backend invocation matches that confirmation; metadata alone is insufficient.
Do not silently fall back to a different model/provider. If unsupported, stop
generation and offer the supported options without choosing for the user.
Ordinary build/timing commands and evaluation of a supplied patch do not require
choosing a generating model. Record any unavailable historical provenance honestly.

## Diagnose, patch and measure

Use [the evidence checklist](references/evidence.md) when forming a hypothesis.
Pair the actual hot source with profile evidence, actual assembly and recorded
CPU/compiler/flags where relevant. Distinguish CPU work from waiting. Missing PMU
events, zero counters or empty reports are not evidence of zero cost. A memory
stall is on-CPU time, so a cpu-clock profile shows it as hot instructions just as
it shows computation; without counters, separate the two with
[the two floors](references/floors.md). Static analysis can suggest a patch; it
cannot establish a runtime speedup.

Before patching a hotspot, measure its share of the end-to-end metric the user
cares about and write down the most a patch could save: removing the hotspot
entirely saves that share and no more. A part that is small in the whole is
worth work only when the user wants that part itself; say which case holds.
Measure the share again after each landing, since shares move.

Keep one reviewable hypothesis per candidate where practical. Do not change the
workload, correctness oracle, metric boundary or gate to make a patch succeed.
Explicitly account for moving work outside the timed window and rare costly paths.
Build and correctness precede performance conclusions. A candidate that touches
data shared between threads, memory ordering, object lifetimes, raw buffers or
alignment also passes the project's address/undefined and thread sanitizer
builds, or their equivalents, on the same tests before it lands; record which
ran, and any report that was already there before the change. In a continuous
line every candidate runs them once, after its confirmation, on the exact tree to
be landed, and a report still ends the candidate. Record actual arm identity
from the execution plan, never infer it from which run is faster. Preserve raw
samples, artifacts, deviations and invalid attempts. Do not discard inconvenient
samples or add attempts after seeing results unless that rule was authorized ahead
of time. Profiling/instrumented runs are separate from promotion measurements.

## Screen candidates, confirm separately

Screening (exploration) only picks candidates: write the screening rule, the
target workloads and the candidate cap into the contract before screening, and
record how many were screened. At most one variant per hypothesis enters
confirmation, the best-screened one. Selected candidates are concluded from
pre-agreed, FRESH confirmation measurements. Screening data is never merged into
confirmation, and the report uses the confirmation result - not the best
screening number, which is naturally inflated by selection.

When writing either rule, read [the decision rule](references/decision-rule.md):
judge on the confidence interval of the paired differences, with rounds fixed
in advance, not on the largest A/A difference, correct for several intervals when
any one of them can decide, and compare the contents of every output, not their
count.

Confirmation also reads the contract's guard metrics on the same runs. A guard
whose whole interval lies beyond its tolerance on the worse side ends the
candidate, or goes to the user as a stated tradeoff; it is never left out of the
report.

Every patch identity stands alone: a patch changed after seeing results is a
new candidate without inherited evidence, and merging two candidates is a new
candidate needing its own confirmation. List screening and confirmation budgets
separately in the contract; "change until it wins" iteration rounds count into
the budget.

## Run a continuous line

A continuous line does not end at the first landing: the confirmed candidate
becomes the baseline and the agent looks for the next. Open one only on an
explicit opening authorization that fixes, once for the whole line: model and
reasoning effort; total budget and candidate cap, with the final re-measure
reserved; allowed changes; the screening and confirmation rules; and the stop
rule - budget spent, N consecutive candidates without a landing, or the landed
version within an agreed distance of the larger floor, whichever comes first.
The floor condition applies only when the allowed changes keep the layout, the
bytes touched and the cores the floors were measured on; changes outside that
can go below the floors, so with them the stop rule uses budget and N alone.
Inside that authorization, do not stop to ask; report at the end.

The signed contract stays in its own file, which `state.json` refers to. It pins
the commit of this skill, and of the reference cards if they are used, and the
line reads both from a frozen export. It overrides the default stop rules when
it names the differences before the first candidate.

N counts hypotheses, not patches: variants of one idea screened together, such
as a sweep of one parameter, count once. A candidate that loses closes its
implementation, not its direction. Before the ledger marks a direction closed,
break the loss down with an instrument (stage probes or a floor, see
[the two floors](references/floors.md)) and name the cost that sank it: a cost
the direction cannot avoid (a handoff latency, the bytes it must move) closes
it; a cost this implementation added (an extra pass, a check another split
would not need) leaves it open for another form. The ledger keeps the
directions by cost type with their state.

Before opening, check that the measurement entry can take a landed version as
its baseline arm. If it can only compare a fixed original with a patch, the
request falls back to an ordinary optimize run and the gap is stated.

1. Accept the measurement entry, then measure [the two floors](references/floors.md)
   of the baseline.
2. Gather fresh evidence on the current landed version and list hypotheses;
   evidence from an earlier version is stale once something lands.
3. Take one candidate through correctness, screening and fresh confirmation
   against the current landed version, never the original.
4. Confirmed: run the sanitizers and the mutation tier on the exact tree, then
   land it as the next baseline. Otherwise record it; the same idea may return on
   a later version as a new candidate that inherits nothing. Floors and callgrind
   counts are measured again on demand, not after every landing.
5. Write the state and the log to disk, then return to step 2 in a fresh session
   until the stop rule fires.
6. Run the full mutation suite, re-measure the landed versions together in one
   final session and draw the chart from those numbers.

Run every step through one runner that answers `PASS`, `FAIL` or `INFRA` in a
capped summary with a log path. `INFRA` means the step could not judge: it never
rejects a hypothesis and never counts as a caught mutation.

The files on disk are the line's memory: `state.json`, under 2 KB, says where the
line is, and the append-only `ledger.jsonl` holds what happened and is queried,
not re-read. After a context reset or in a new session, start from the state and
the contract it names and continue from its next step, never from recollection.
Keep the user's auto-compact window as the backstop and change sessions between
candidates. The layout, session rules, runner, hooks and the final re-measure are
in [the continuous-line rules](references/continuous-line.md); the reference
helper is `scripts/line_state.py`.

## Interpret and stop

Keep separate: raw verdict; stage and observed sample count; correctness and
infrastructure validity; evidence-only status; current promotion authority; user
authorization to commit, merge, push or open a PR. Never infer a terminal state
from a missing final stage or a completed timing process. Unknown states remain
unknown and require schema review; they are not rejection, success or a zero
denominator row.

Performance claims go through the project's performance-gated path; do not
reroute a performance patch through a correctness-only bypass. A noisy
single-run signal is not promotion. Research artifacts are not production
authorities. Use the project's actual verdict labels; do not invent new ones.

A correctness failure, a failed screen or an unconfirmed or noisy confirmation
ends that candidate: record it with its cost. A run stops on the agreed budget,
invalid evidence (a measurement entry that fails acceptance or breaks mid-run),
a scope violation, or a stop rule written down in advance; outside a continuous
line, a run also stops once its candidates have ended. An idea that needs a
change outside the allowed scope is recorded, not tried. An unresolved result
is retried only under a retry rule authorized ahead of time. Do not
automatically enlarge samples, train a new judge, change the target (workload,
metric or code under optimization) or start a paper study; inside a continuous
line the next hotspot in the same target is not a new target. A valid accepted
verdict supports a scoped evidence claim, not automatic integration or a
promise of general performance improvement.

When the developer and the agent agree the line has converged - the stop
condition is reached and correctness plus a final representative re-measure
pass - draw the final chart per [the convergence chart rules](references/convergence.md).
In a continuous line the stop rule in the opening authorization is that
agreement, given ahead of time: when it fires, re-measure and draw without
waiting, and report which condition fired, how far the last landed version is
from its floors and on which design those floors were measured, and which
directions are still open - never that nothing is left. Only landed, confirmed
optimizations become points; every other candidate goes in the table under the
chart.

## Before landing, and after

Before asking to push or merge:

1. Run the full correctness suite, sanitizer builds included, on a clean
   export of exactly the commit to be pushed, built with the contract's build
   configuration.
2. Re-check on the real or most representative workload the contract names:
   at least that outputs match the base version, and the target and guard
   metrics where that workload allows timing. Cover the differences listed
   under workload distance. If no such workload is reachable, say the result
   rests on the fixture alone.
3. Leave the means to catch a later regression: the benchmark entry with its
   workload and build configuration, and a test for each behavior a candidate
   could break, shown to fail on a deliberately broken version. Put them in
   the target repository when the allowed changes include it; otherwise hand
   them over as files.

A change to the build configuration, the host setup or code outside the
allowed scope is never mixed into a code candidate. It is proposed separately,
with its own measurement.

## Hand off in plain language

Report briefly in the user's language: what changed or was diagnosed; what evidence
supports it; what remains unknown; measured cost; next authorized action. Link the
patch and evidence using real absolute paths. Separate local commit, remote push
and PR status. Give a useful intermediate result without calling a plateau
"convergence" or a fixture test "live performance validation".
