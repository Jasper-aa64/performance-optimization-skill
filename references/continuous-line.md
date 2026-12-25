# Continuous line

Read this when opening a line and whenever a session resumes one. Every
candidate still follows `SKILL.md`; this file adds what holds across candidates.

## Opening authorization

Written before the first run into a signed contract in its own file, never
rewritten. `state.json` is rewritten after every step, so it refers to the
contract by path and does not hold a copy. Keep the contract in git where the
project allows it. No hash of it has to be recorded by hand: an equal hash does
not show when the file was frozen. The contract fixes:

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
- which correctness checks run at which gate, and how often the full mutation
  suite runs ([which check runs when](decision-rule.md#which-check-runs-when));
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

## State and ledger

One directory per optimization line, under the result path named in the
contract. The runner writes the state and the log; the agent reads them through
short queries and does not edit them by hand.

- The signed contract, in its own file.
- `state.json`, under 2 KB, replaced after every step: the path of the contract
  and the pinned commits; the landed version (k, hash); the candidate in flight
  with its base, patch hash, stage and last verdict; consecutive misses; budget
  spent and left by stage; the last floors, the version they were measured on and
  whether they are `stale`; landings since the last full mutation run; the next
  step; the log paths it needs.
- `ledger.jsonl`, append-only, one JSON object per event. A candidate's record
  has its id, base version, hypothesis, card, patch SHA, correctness, screening
  result, confirmation result, verdict, cost and evidence path. Acceptance,
  floors, landings, amendments and the state of each direction are records too.
  A correction is a new record that names the old one.
- `ledger.md` and the candidate table `candidates.tsv`, rendered from the log at
  checkpoints for people to read: the measurement-entry acceptance (A/A noise,
  the mutations the correctness gate caught); the floors that were measured (how
  built, build hash, version, value, interval), with a short A/A of that version
  from the same session and the smallest change the confirmation rule can resolve
  at its speed, so a later "unconfirmed" can be read against it; the landed chain
  (k, version hash, candidate, confirmed change against k-1 with its interval);
  budget by stage; and the directions, grouped by cost type (work that can be
  removed, computation, waiting for data, synchronization and handoff, more cores
  where allowed): for each, the candidates tried and its state - untried, open,
  or closed by a measured cost of the direction itself, with that measurement.

Before opening a hypothesis, query the log instead of reading it whole: has this
idea been tried, and what sank it? `scripts/line_state.py` is a reference helper
that enforces the size of the state and caps a query at 10 lines:

```text
python <skill>/scripts/line_state.py --dir <line-dir> show
python <skill>/scripts/line_state.py --dir <line-dir> find kind=candidate prefetch
```

Raw records stay in the per-run directories the log points to; the log
summarizes them and never replaces them.

## Sessions and resuming

- One candidate, one persistent session. When it has landed or been recorded and
  the state is written, start a fresh session for the next one. A typical
  candidate should then finish without a compaction.
- Keep the user's own auto-compact window, 300k tokens for example, as the
  backstop. Do not lower it to save tokens: every compaction rewrites the cache
  and is followed by the same files being read again.
- A session interrupted inside a candidate is resumed, not replaced.
- After a compaction, re-read only the state and the lines about to be edited,
  not the ledger, the core headers or the whole contract. A `SessionStart` hook
  puts the state back without being asked:

```json
{"hooks": {"SessionStart": [{"matcher": "compact", "hooks": [
  {"type": "command",
   "command": "python \"<skill>/scripts/line_state.py\" --dir \"<line-dir>\" show"}]}]}}
```

A new session, or one that follows a crash, reads the state first, then the
contract it names with its amendments. Check that the checkout's landed version
matches the state's hash, that the state agrees with the last records of the log,
and that any run in flight left complete records. An incomplete run is invalid:
rerun it as a new attempt counted in the budget, never fill it in. Then continue
from the next step. Never rebuild state from memory or from the conversation.

## One runner

Every step goes through one entry point supplied by the project, on every
machine the line uses: build, unit tests, replay or output check, screen,
confirm, sanitizers, mutants, land. It holds the host lock, sets the
environment, writes the full output to a file and updates the state and the log.
What no verb covers goes through its audited escape hatch,
`exec --reason "..." -- <cmd>`, which logs, caps and times the command the same
way. A reason that keeps coming back is a missing verb: add the verb.

Verdicts have three states:

| Verdict | Meaning |
|---|---|
| `PASS` | the step ran to the end and its check holds |
| `FAIL` | the step ran to the end and its check does not hold |
| `INFRA` | the step could not judge: a missing tool, a lost connection, a full disk, an occupied lock |

`INFRA` never rejects a hypothesis, never adds to the consecutive misses and
never counts as a killed mutant. Fix the cause and run the step again; its cost
still counts in the budget. A mutant that does not compile is reported on its
own line, neither killed nor surviving. Keep the real exit code: a pipe into
`tail` can replace a failure with success.

Output caps, enforced by the runner where it can:

| Output | Cap |
|---|---|
| `PASS` | 1 line, 300 characters |
| `FAIL`, `INFRA` | 3,000 characters: log path, then the first error |
| ad-hoc command | 6,000 characters, the rest in a file (`BASH_MAX_OUTPUT_LENGTH=6000`; check whether it also covers any other shell tool in use) |
| disassembly | one symbol, 120 lines |
| source read | the range needed, 200 lines |

If raw output lives inside the checkout, keep it under `/runs/` and list that
directory in `.git/info/exclude` (`git rev-parse --git-path info/exclude` prints
the path, also from a worktree) after checking that no build input is in it. Do
not make `git status -uno` the habit instead: it also hides a new source file
that was never added.

## Hooks against bypass

A short verdict helps only if the steps go through the runner. A `PreToolUse`
hook on the shell and file-writing tools can refuse direct calls to the mutation
script (`mutation_check.sh` or the project's equivalent), new ad-hoc wrapper
scripts and raw `git checkout`, and name the verb to use instead: exit code 2
blocks the call and returns stderr to the agent. Add it only once those verbs and
`exec` work, or it blocks the line rather than the detour. It matches text, so it
is a reminder, not a security boundary.

## Worktrees (optional)

Switching one checkout between versions costs time and rebuilds. Three
persistent worktrees avoid it: `base` holds the landed version, `cand` the
candidate, applied as a recorded patch, and `mut` the mutations, so that a crash
cannot leave a mutant in a candidate.

- The path of a build can change its binary. Give the worktrees paths of equal
  length, map them to one prefix with `-ffile-prefix-map`, and run the same
  commit from `base` and `cand` as an A/A check before trusting a timing.
- Never build or mutate in one worktree while another is being timed.
- Refuse to reset `cand` when its diff differs from the recorded patch.

## Measuring against the landed version

- The baseline arm of every screen and confirmation is the current landed
  version. The original appears again only in the final re-measure.
- After a landing, profile again before choosing the next hypothesis: the
  hotspot moves. Floors and callgrind counts are taken on demand
  ([two floors](floors.md#when-to-measure-them-in-a-continuous-line)), not after
  every landing.
- The sanitizers and the mutation tier run on the exact tree to be landed, after
  the confirmation ([decision rule](decision-rule.md#which-check-runs-when)).
- Results of candidates screened against the previous version are stale once
  something lands: rebase and screen them again as new candidates, or drop them.

## Ending

When the stop rule fires, run the full mutation suite uncached, with nothing else
on the host. Then re-measure the original and every landed version in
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
