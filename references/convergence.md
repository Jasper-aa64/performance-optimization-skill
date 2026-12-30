# Final convergence chart

At the agreed stop, verify the final tree and independently compare
original versus final for aggregate gain. That comparison alone cannot
support a curve or prove convergence. To draw the chart, interleave
all landed versions in one fresh matched campaign under the
[ending rules](continuous-line.md#ending). Report uncertainty on adjacent
changes, including regressions. Preserve raw data and label drafts.

## What becomes a point

- Point 0 is the baseline before the line started.
- Point k is the safe baseline after the k-th landed optimization: a candidate
  that passed correctness and was confirmed on fresh data under the contract.
  In a continuous line it was confirmed against point k-1, the preceding landing.
  Exploration parents and unlanded branches stay off the curve.
- Everything else stays off the line and goes in a table under the chart
  (candidate, result, handling): rejected, unconfirmed or noisy, pending,
  diagnostic builds, synthetic probes, dry runs and incomplete checks.
  A verified Phase B landing qualifies like a source change. That table is the evidence for why the line stopped.
- A bundle of small changes becomes one point only after the bundle itself is
  confirmed as a new candidate; its members never enter the curve one by one.
- Re-measuring the same code at another sample size or workload tier is
  evidence for an existing point, not a new point.
- If nothing landed, draw no convergence line; report the candidates in the
  table instead.

## Hard rules

- One metric per chart. Different interfaces, paths or statistics get separate
  charts; do not join them into one cumulative curve or replace the single line
  with panels.
- No smoothing: never add a point to make the curve look steadier, never drop
  the baseline, never hide a regression between landed points.
- Cumulative change, in the metric's own unit: `gain = start - end` and
  `ratio = (start - end) / start` for lower-is-better metrics. For
  higher-is-better metrics flip the sign and say so in the subtitle.
- Correctness-first tasks may add a separate diagnostic chart (for example a
  count of mismatches). Its title and axis say what it measures; it is never
  a gain chart.

## Style

- Line chart, default about 1040 x 640 (adjust height per chart via `--height`
  and tune the Y-axis ceiling to the data range so step-by-step drops stay
  visually distinct rather than flattened), light horizontal grid only.
- Title top-left in bold: `Landed safe optimizations: N` (Chinese:
  `已合入安全优化：N个`).
- Subtitle right under it: `start -> end, cumulative gain X <unit> / Y%`.
- X axis: iteration. Y axis: the metric with its unit.
- Blue line (`#3f7be0`), white points with blue edges, each point's value in
  bold under it, each optimization's name slanted along its segment.
- Optional footer bottom-right in small grey text. Include only metadata
  supplied by the caller. Omission leaves the footer blank.

## Rendering

`scripts/render_convergence_chart.py` renders this style as dependency-free SVG
from a TSV with one row per point:

```text
python <skill-root>/scripts/render_convergence_chart.py \
  --input <points.tsv> --output <chart.svg> \
  --x-column iter --y-column <metric> --label-column label \
  --title "Landed safe optimizations: N" \
  --subtitle "start -> end, cumulative gain X <unit> / Y%" \
  --x-title "Iteration" --y-title "<metric> (<unit>)" --unit "<unit>" \
  --footer "<environment> · <gate>"
```

Supply a verified baseline and its landed successors. Repeat `--filter key=value`
for exact AND conditions such as `--filter series=main --filter include=yes`.
The deprecated `--safe-only` preserves an older adapter's filtering behavior.
Neither option verifies evidence. Use `--remap-x` for sequential indices,
`--zero-min` for a zero origin and `--x-title` to localize the axis.
