# Measuring on Windows

Read this when a physical Windows machine takes the timing or counter job in
[the split](splitting-machines.md).

## Hardware counters

Linux `perf` does not run on Windows. The kernel's event tracing (ETW) exposes
some of the same counters to an administrator, with no driver. `xperf` or `wpr`
from the Windows Performance Toolkit can record them. If nothing may be
installed, [`scripts/windows/pmc.cpp`](../scripts/windows/pmc.cpp) is a small
reader that uses system interfaces. The example assumes MinGW-w64 g++,
compatible Windows ETW headers and libraries, and elevated permissions.
The control loops require x86-64 GNU-style assembly and assume 64-byte
cache lines for the pointer chase. Verify these assumptions locally.

```text
g++ -O2 -municode -static pmc.cpp -o pmc.exe -ladvapi32
pmc count  TotalIssues,BranchMispredictions -- prog.exe args
pmc sample TotalIssues 100003 out.txt -- prog.exe args
```

- `count` reads the counters at every context switch and totals them per thread.
  The main thread is marked `*`.
- `sample` records the instruction address every N events, which tells which
  function the event belongs to. Use the source `Timer` for time.
- Only a few counters can be read in one run. Pass a few names and repeat.

### Check every event against a known answer

The names come from old CPU models. On a new CPU an event may stay at zero, or
count something other than its name. Accept one only after it matches programs
whose answer is known. [`scripts/windows/ctl.cpp`](../scripts/windows/ctl.cpp)
has a counted loop, predictable and random branches, and pointer chases through
buffers of several sizes. Run each at N and 3N operations and divide the
difference by 2N, to reduce fixed startup bias. Repeat to quantify startup variability.

## Timing

Check A/A and known slowdowns per environment. Record placement and priority
where applicable. Do not extrapolate across kernels for wakeups or tails.
If process modes differ, diagnose initialization and address effects using
[controlled repeats](splitting-machines.md#before-trusting-a-small-difference).

## Worked example

Startup varied around a billion instructions in one investigation.
On one AMD Zen 3 desktop:

| Event name | What it counted |
|---|---|
| `TotalIssues` | retired instructions |
| `BranchMispredictions` | mispredicted branches, 0.5 per random branch |
| `DcacheAccesses` | about one per load |
| `DCRefillFromSystem` | all L1 data misses, including those that hit L2 |
| `DCL1DTLBMissL2DTLBHit` | first-level TLB misses that hit the second level |
| `IcacheMisses`, `ICRefillFromL2` | include prefetch; only good for comparing two builds |
| `DcacheMisses`, every L2 event | always zero |

That gives instructions, the L1 data miss rate, branch mispredictions and TLB
misses. L2 and L3 miss rates were not available. Repeat the check on any other
CPU; this table is an example, not a reference.

Different copies of the same executable differed by a few nanoseconds
across rounds. The first runs of some files took twice as long, with
additional allocator instructions. Neither observation establishes a general
Windows placement rule. Two 32-round A/A runs yielded intervals with half
widths of 3 and 8 ns on this desktop. Recalibrate on the actual target.
