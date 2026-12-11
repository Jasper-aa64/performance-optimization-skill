# Measuring on Windows

Read this when a physical Windows machine takes the timing or counter job in
[the split](splitting-machines.md).

## Hardware counters

Linux `perf` does not run on Windows. The kernel's event tracing (ETW) exposes
some of the same counters to an administrator, with no driver. `xperf` or `wpr`
from the Windows Performance Toolkit can record them. If nothing may be
installed, [`scripts/windows/pmc.cpp`](../scripts/windows/pmc.cpp) is a small
reader that uses only system interfaces:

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
difference by 2N, so process start-up drops out. Start-up alone was about a
billion instructions here and varied between runs, so use long runs and repeat.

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

## Timing

- The load address of an executable is chosen per file and stays the same until
  reboot. Two copies of one build can differ by a few nanoseconds in every round,
  and more rounds only make that bias look significant. Rotate several copies.
- The first runs of a newly written file can be much slower: some builds took
  twice as long per operation. Those runs also executed more instructions, most of
  them in the system allocator, so the program took another path; the machine was
  not slower. What selects that path in a new file was not established. Warm each
  copy until its readings settle, and report any round that is voided.
- Pin the hot thread and raise the process priority. Leave system settings alone.
- The precision varies by day. Two 32-round A/A runs on the same desktop gave
  +/- 3 and +/- 8 ns, the second because of two outlier runs, against about
  +/- 9 ns on a VM. Accept the entry again for every line.

Windows cannot stand in for Linux on system calls, wakeups, scheduling or tail
latency.
