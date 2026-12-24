# Continuous line

Read this when opening a line and whenever a session resumes one. Every
candidate still follows `SKILL.md`; this file adds what holds across candidates.

## Opening authorization

Written before the first run into a signed contract in its own file, never
rewritten. `ledger.md` is rewritten after every step, so it refers to the contract
by path and does not hold a copy. Keep the contract in git where the project
allows it. No hash of it has to be recorded by hand: an equal hash does not show
when the file was frozen. The contract fixes:

- the commit of this skill, and of the reference cards or blog if the line uses
  them. Read both from a frozen export of those commits, so that editing either
  one during the line does not change its rules;
- model and reasoning effort for patch generation;
- total budget in the project's unit, the candidate cap, and the part reserved
  for the final re-measure;
- allowed changes, and what stays frozen: data layout, threads and cores,
  workload parameters, the build configuration and host state recorded in the
  contract, the timing boundary;
- the screening rule and the confirmation rule (sample size, statistic, decision
  threshold), the same for every candidate of the line, written per
  [the decision rule](decision-rule.md);
- the stop rule: budget spent, N consecutive candidates without a landing, or
  the landed version within an agreed distance of the larger floor
  ([two floors](floors.md)), whichever comes first. The floor condition is
  allowed only when the allowed changes keep the layout, the bytes touched and
  the cores the floors were measured on; if the line may change any of them, the
  stop rule is budget and N alone. N counts hypotheses: variants of one idea
  screened together count once. Say whether the candidate cap counts
  hypotheses or patches, and size the cap and N against the cost of one
  candidate on this host, so that as far as can be foreseen the budget, not a
  count, ends the line. State what share of the candidate budget N, and the cap,
  would spend if every candidate failed at screening: a small share means the
  count will end the line first.

The signed contract overrides the default stop rules here and in `SKILL.md` when
it names each difference before the first candidate. A difference it does not
name leaves the default in force.

A later change from the user is appended to the contract as an amendment with
its date and source and applies only to candidates opened after it; it never
relabels earlier results.

## Ledger

One directory per optimization line, under the result path named in the
contract:

- the signed contract, in its own file;
- `ledger.md`, rewritten after every step: the path of the contract and the
  pinned commits; the measurement-entry acceptance (A/A noise, the mutations the
  correctness gate caught); the floors of each landed version (how built, build
  hash, value, interval), with a short A/A of that version from the same session and the
  smallest change the confirmation rule can resolve at its speed, so a later
  "unconfirmed" can be read against it; the landed chain (k, version hash,
  candidate, confirmed change against k-1 with its interval); budget spent and
  left by stage (acceptance, floors, screening, confirmation, final reserve);
  the directions, grouped by cost type (work that can be removed,
  computation, waiting for data, synchronization and handoff, more cores where
  allowed): for each, the candidates tried and its state - untried, open, or
  closed by a measured cost of the direction itself, with that measurement;
  and one line naming the next step and the version it applies to.
- `candidates.tsv`, one row per candidate, appended: id, base version,
  hypothesis, card, patch SHA, correctness, screening result, confirmation
  result, verdict, cost, evidence path.

Raw records stay in the per-run directories the ledger points to; the ledger
summarizes them and never replaces them.

## Resuming

After a context reset, a crash or in a new session, read `ledger.md` first, then
the contract it names with its amendments. Check that the checkout's landed
version matches the ledger's last hash and that any run in flight left complete records. An incomplete run is invalid: rerun it
as a new attempt counted in the budget, never fill it in. Then continue from the
next step. Never rebuild state from memory or from the conversation.

## Measuring against the landed version

- The baseline arm of every screen and confirmation is the current landed
  version. The original appears again only in the final re-measure.
- After a landing, profile again before choosing the next hypothesis: the
  hotspot moves. Run the mutation checks again too
  ([decision rule](decision-rule.md)).
- Results of candidates screened against the previous version are stale once
  something lands: rebase and screen them again as new candidates, or drop them.

## Ending

When the stop rule fires, re-measure the original and every landed version in
one session, interleaved on the same host with the sample size reserved at the
opening, and draw the chart from those numbers; confirmation numbers from
different sessions are never joined into one line. A landed version that does
not beat its predecessor in this re-measure stays on the chart and is reported
as one of two things: a regression, when the interval of the paired differences
lies wholly on the slower side, or unresolved, when it contains 0. Unresolved
does not mean the gain was false, only that this session could not show it. The
report names the stop condition that fired, the landed chain, the distance from
the floors, the candidate table, the budget used and the directions still open.
A count that fired with most of the budget unspent is said so in plain words.
