# Working on a virtual machine

Read this when the development host is a VM or container host whose hardware
counters are missing. Cache-miss rates, IPC and top-down analysis are then
unavailable from `perf`, but most of the questions they answer can still be
answered by combining three signals that do work: sampled time, counted
instructions and traced system calls.

## Find out what is missing

Probe, do not assume. `systemd-detect-virt` names the hypervisor, then count
one event that cannot be zero:

```bash
perf stat -e cycles,instructions,cache-misses,branch-misses -- <busy program>
```

- `<not supported>` or 0 means unavailable, and `perf` still exits with 0.
- Do not trust a raw event because it returns a number. Check it against a loop
  with a known iteration count, at two lengths. On one VMware guest raw event
  `0x3c` (cycles) returned a plausible value that was exactly elapsed time x the
  nominal frequency, while every other raw event stayed 0: the hypervisor was
  synthesizing it. Derived ratios would have looked real.
- Without working events, top-down analysis is not possible. Say so; do not
  approximate it from samples. The proper fixes are exposing the virtual PMU
  (a hypervisor setting, the administrator's decision, usually with the guest
  powered off) or a physical Linux machine with the same compiler and build.
- A roofline needs floating-point operations and bandwidth. It suits numeric
  kernels, not code made of hashing, lookups, branches and allocation, with or
  without counters.

## Signals that still work

| Signal | Tool | What it cannot see |
|---|---|---|
| Time per function | `perf record -e cpu-clock` | why the time is spent |
| Instructions per function, exact call counts | `valgrind --tool=callgrind` | time, kernel work, contention between cores |
| Simulated L1 and last-level misses | callgrind `--cache-sim=yes` | prefetching, out-of-order overlap, other cores |
| System calls | `strace -f -c` | their cost: tracing slows every call, so use the counts only |
| Real core frequency | a loop of known cycles, below | |

### Count only the hot path

```bash
valgrind --tool=callgrind --toggle-collect='<full demangled signature>' \
  --cache-sim=yes --branch-sim=yes --I1=32768,8,64 --D1=32768,8,64 \
  --LL=1048576,16,64 --callgrind-out-file=cg.out ./prog
callgrind_annotate cg.out
```

- `--toggle-collect` limits counting to the measured function and what it
  calls, so setup and the harness drop out. Match the metric boundary.
- Take cache sizes from `lscpu`. Only two levels are simulated: set `LL` to the
  L2 size to ask what leaves L2, or to the L3 size to ask what goes to memory.
- Use fewer operations than the timing run; expect a slowdown of tens of times.
  Divide by the number of operations, warmup included if it was counted.
- Run the correctness check on this run too, and run the same build twice to
  see how repeatable the count is.
- An older valgrind cannot read DWARF 5. Build the instrumented copy with
  `-gdwarf-4`, or rely on the symbol table.

## Combine time and instructions

Sample only stacks that contain the measured function, so both tools cover the
same boundary. For each function:

    ratio = share of time / share of instructions

| Ratio | Reading | Next |
|---|---|---|
| Around 1 or below | Time follows the instruction count | Remove work: fewer calls, shorter keys, cached results |
| A few times 1, small function, simulated misses near 0 | Expensive instructions | Disassemble it: `lock`-prefixed instructions, `xchg`, `div`, fences |
| A few times 1, simulated misses concentrated here | Waiting for data is the suspect | [The two floors](floors.md), or a layout change, then measure |
| Tens or more, a handful of instructions | The function is a system-call wrapper; kernel entry is billed to it | `strace -c` for the count, the call chain for who asks |

Read the ratio together with the function's share of time: a ratio of 5 on 1%
of the time is worth at most that 1%.

Then check the whole path, to see whether it is waiting at all:

    effective IPC = instructions per operation / (time per operation x real frequency)

The frequency `lscpu` prints may not be the one the core runs at. Measure it on
the pinned core: time a billion iterations of `dec; jnz` (one cycle each on
current Intel cores) and, as a cross-check, a chain of dependent `imul` (three
cycles each). Use the result only when the two agree.

This IPC is an estimate: the instructions are user-space only, and the two
numbers come from different runs. It separates 0.5 from 2, not 2.0 from 2.2.

## Traps in the simulated numbers

- Simulated misses and mispredictions are counts from a simple model, not
  costs. Multiplying them by textbook penalties can exceed the whole measured
  time, especially instruction-cache misses and indirect branches. When that
  happens the model is wrong, not the clock.
- Use them to compare two versions, or to point at a function. Never report
  them as the machine's miss rate.
- Threads run one at a time under valgrind, so a change that removes lock
  contention or cache-line bouncing shows little or nothing.
- Instruction counts exclude the kernel. A patch that removes system calls
  shows a far smaller drop in instructions than in time.

## Instruction counts below the timing noise

Counts of a deterministic path repeat to a small fraction of a percent, while
timing on a VM may not resolve 10%. So for a candidate whose timing effect is
smaller than the noise, the count answers whether work was really removed, and

    expected saving = instructions saved / (effective IPC x real frequency)

says whether the timing result is the size it should be. This screens and
explains candidates that remove work; it does not land them. Landing still needs
the contract's timing confirmation, because fewer instructions can be slower.

## Timing on a VM

- Pin the hot thread to one core and start the process on the other cores, so
  that lazily created threads inherit a mask without the hot core. Confirm with
  `perf record -e sched:sched_switch -C <core>` that only the hot thread and
  idle run there.
- Interleave the arms and repeat the A/A check after each landing: the noise
  shrinks as the code gets faster. Use it to check the entry and to choose the
  number of rounds, not as the landing threshold
  ([the decision rule](decision-rule.md)).
- The far tail includes timer interrupts and the hypervisor taking the core
  away. Run an empty loop on the same core to see how much of it is the host.
- Kernel-heavy costs can be larger on a VM or an old kernel than on the
  production host. State the environment next to any gain from removing system
  calls.

## Adding a physical machine for timing

When the VM can count instructions but times poorly, split the work: count on
the VM with callgrind, time on a physical desktop, even one with another
operating system or CPU vendor.

1. Build the same source on both. Keep missing system headers in a separate
   shim directory, never in the product code.
2. Run the output check on both and compare the hashes. Different output means
   the two machines are not measuring the same program.
3. Rank candidates that remove work by instruction count on the VM.
4. Confirm in interleaved rounds on the desktop, with its own A/A.
5. Confirm the final version once on a machine like the one it will run on.

Never subtract or average times across the machines. Compare the direction and
rough size; CPU and compiler change the nanoseconds.

On Windows, two things disturb the A/A:

- The load address of an executable is chosen per file and stays the same until
  reboot. Two copies of one build can differ by a few nanoseconds in every
  round, and more rounds only make that bias look significant.
- The first runs of a newly written file are noisier. The cause was not
  established; background scanning of new files is one candidate.

So prepare several copies of each arm, run each one twice unrecorded, then
rotate through them. On the path below, 32 A/A rounds went from about +/- 9 ns
on the VM to +/- 3 ns on a desktop, and both changes measured on both machines
were faster on both: 43 and 47 ns for one, 37 and 50 to 60 ns for the other.

A desktop does not replace the VM for system calls, wakeups, scheduling or tail
latency: those belong to the operating system being measured.

## Worked example

A market-data-to-order path in a C++ trading framework, on a VMware guest with
no counters (nominal 2.0 GHz, measured 2.68 GHz):

| Version | Instructions per tick | Time per tick | Effective IPC |
|---|---|---|---|
| Original | 9,543 | 8,327 ns | 0.43 |
| Bookkeeping moved off the hot thread | 8,493 | 4,529 ns | 0.70 |
| Time conversion cached | 5,630 | 951 ns | 2.2 |

- Second version: `__xstat` ran 10 instructions per tick, 0.1% of the total,
  and took 20% of the samples, a ratio near 170. Another 15% was in the kernel.
  `strace` counted one `stat` per tick: with `TZ` unset, glibc's `mktime`
  checked `/etc/localtime` every time. Caching the conversion removed 34% of
  the instructions and 79% of the time.
- Third version: no function stood out. The highest ratios, 3 to 5, belonged to
  short functions with `lock`-prefixed instructions, about 5% of the time
  together. About 8 simulated L1 data misses per tick and fewer than one beyond
  L2, with an IPC of 2.2, say the path is not waiting for data; what is left is
  instructions spread over many string-keyed lookups. The simulator also showed
  114 instruction-cache misses per tick. Whether those cost anything is a
  front-end question, and it stays open until real counters are available.
- A later candidate measured 128 ns faster against a noise threshold of 140 ns,
  so it did not land. Counting showed 664 fewer instructions per tick (12%),
  while the same build counted twice differed by 0.04%. The expected saving was
  about 112 ns: the effect was real and the rule was wrong. Judged on the
  interval of 32 fresh pairs it landed, at 133 +/- 18 ns.
