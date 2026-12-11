# Splitting the work across machines

Read this when no single machine can count, time and represent production. The
split is by capability, not by brand: any two machines work as long as each job
goes to one that can do it.

## Give each job to a machine that can do it

| Job | What it needs | What it answers |
|---|---|---|
| Output check | every machine used | whether they all run the same program |
| Instruction count | any machine with callgrind; a VM is fine | whether a patch removed work, and where |
| Timing | the quietest machine, usually physical | whether the patch is faster |
| Hardware counters | a machine that exposes them | why the remaining time is spent |
| System calls, wakeups, tail latency | the operating system that runs production | the parts a desktop cannot stand in for |

Write the assignment into the contract before the first run, with the reason for
each row. One machine may hold several rows. A job with no capable machine is
recorded as a gap.

Two environment-specific guides go with this page. Read one only when it applies:

| In hand | Read |
|---|---|
| A virtual machine without counters | [working on a virtual machine](virtual-machine.md) |
| A physical Windows machine | [measuring on Windows](windows-machine.md) |

## The loop

1. Build the same source on each machine. Keep missing system headers in a
   separate shim directory, never in the product code.
2. Run the output check on each and compare the hashes. Different output means
   the machines are not measuring the same program.
3. Accept the timing entry: an A/A, and a deliberate slowdown the size of the
   smallest effect that matters.
4. Use counts and counters to find a candidate, and write down what it saves.
5. Screen and confirm it on the timing machine, in interleaved rounds, against
   its exact parent build.
6. Re-check the final version once on the machine closest to production.

Never subtract or average times across machines. Compare the direction and the
rough size; CPU and compiler change the nanoseconds. When a change helps on one
machine only, report both numbers and say which machine resembles production. A
clock read, for example, can be expensive on a VM and nearly free on a desktop.

## Before trusting a small difference

- **Cost of the clock.** Time an empty interval and state it. It is inside every
  reading. Differences are unaffected, percentages are not.
- **New executables.** Give each arm several copies and run them unrecorded until
  their readings agree, then rotate through them. A fixed number of warmup runs
  is not always enough.
- **Code placement.** Pad the source files with unreachable bytes and time a few
  such builds. Their spread is what moving code around costs or gains by luck. A
  gain no larger than that spread needs another explanation, such as fewer
  instructions, before it counts.
- **Two modes.** If one build sometimes runs in a clearly slower mode, count
  instructions in both modes before blaming the machine. More instructions means
  the program took another path, often inside the allocator.
- **Exact parent.** Compare a candidate with the build it was made from. A parent
  that still contains a dropped patch hides a real gain or invents one.
- **Retry after landings.** A small candidate can be masked by a larger cost
  beside it. Screen it once more when that cost is gone, as a new candidate.

## Worked example

The market-data-to-order path from the virtual-machine guide, with a VM for
counting and a Windows desktop for timing and counters:

- The counters showed about one L1 data miss and 0.02 mispredicted branches per
  tick. The path was not waiting for data or guessing wrong, so every candidate
  aimed at removing work: one lookup instead of several, one hash instead of one
  per layer, fewer copies of the same string.
- The clock interval alone was 26.7 ns of every reading.
- Four placements of the same source spread over about 7 ns.
- One build ran at about 200 or 470 ns per tick depending on the process. The
  slow runs executed about 4,400 more instructions per tick. On other runs,
  attribution by module put most of the growth in the system allocator.
- One patch showed +0.3 ns when first tried and -14.2 +/- 6.9 ns, 12 rounds of
  12, after two later landings.
- Five groups of patches landed. On the desktop the path went from 431 to 210 ns
  per tick, -221 +/- 4; on the VM from 566 to 361 ns, -204 +/- 10. Instructions
  fell from 3,158 to 1,942 per tick.
