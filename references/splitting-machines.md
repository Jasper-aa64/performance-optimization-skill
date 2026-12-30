# Splitting the work across machines

Assign roles across the available hosts or replicas by capability.
Use one machine for multiple roles when it satisfies their requirements.

## Give each job to a machine that can do it

| Job | What it needs | What it answers |
|---|---|---|
| Behavior | contract oracle on every host | whether outputs meet the same requirements |
| Work counts | compatible instrumentation, e.g. Callgrind | whether a change removes work |
| Timing | representative environment with calibrated sensitivity | whether the target improves |
| Hardware counters | validated events | possible mechanisms |
| OS and tail behavior | representative runtime, kernel, load and placement | deployment-specific effects |

Write the assignment into the contract before the first run, with the reason for
each row. One machine may hold several rows. A job with no capable machine is
recorded as a gap.

Two environment-specific guides go with this page. Read one only when it applies:

| In hand | Read |
|---|---|
| A virtual machine without counters | [working on a virtual machine](virtual-machine.md) |
| A physical Windows machine | [measuring on Windows](windows-machine.md) |

## The loop

1. Record matched inputs, source, build or runtime manifests, dependencies
   and any platform shims. Validate behavior on each host.
2. Accept the timing entry with A/A and a deliberate slowdown under the
   [declared pairing design](decision-rule.md#pairing-strategy).
3. Use diagnostic hosts to rank hypotheses. Screen and confirm the whole
   candidate against the current landing in matching conditions.
4. Verify on representative deployment resources. Report each host's
   results. Pool only under a predeclared blocked analysis. Never assign
   one version exclusively to a different host and attribute the gap to code.

## Before trusting a small difference

- Measure clock overhead and variability against the timed interval.
- If file placement or initialization is suspect, compare identical copies
  and log addresses. Predeclare warmup, rotation and stop limits. Preserve
  all observations including startup. Copies share one content identity.
- For multiple timing modes compare instructions, allocator paths and host
  traces before attributing the cause.
- Check the actual landed base. Revisit a masked effect only with a changed
  premise and a new candidate under the search contract.

## Worked example

The market-data-to-order path from the virtual-machine guide, with a VM for
counting and a Windows desktop for timing and counters:

- The counters showed about one L1 data miss and 0.02 mispredicted branches per
  tick. These observations led to candidates aimed at removing work, including one lookup instead of several, one hash instead of one
  per layer, fewer copies of the same string.
- The clock interval alone was 26.7 ns of every reading.
- One build ran at about 200 or 470 ns per tick depending on the process. The
  slow runs executed about 4,400 more instructions per tick. On other runs,
  attribution by module put most of the growth in the system allocator.
- One patch showed +0.3 ns when first tried and -14.2 +/- 6.9 ns, 12 rounds of
  12, after two later landings.
- Five groups of patches landed. On the desktop the path went from 431 to 210 ns
  per tick, -221 +/- 4; on the VM from 566 to 361 ns, -204 +/- 10. Instructions
  fell from 3,158 to 1,942 per tick.
