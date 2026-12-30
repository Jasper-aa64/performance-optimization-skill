# Working on a virtual machine

Use this guide when a VM or container limits access to hardware events.
The following Linux examples are conditional on tool availability. Samples,
instruction counts and syscall traces provide partial diagnostic evidence.

## Find out what is missing

On Linux, try `systemd-detect-virt` and probe a known workload.

```bash
perf stat -e cycles,instructions,cache-misses,branch-misses -- <busy program>
```

- Unsupported events are unavailable even if the command succeeds. A zero
  can be genuine. Check permissions, scheduling and a positive control.
- Validate raw events at multiple known loop lengths. Reject implausible
  scaling or synthesized counts. Without validated events, skip TMA and
  hardware ratios. An administrator may expose a virtual PMU, or use a
  capable host. Use Roofline only with meaningful work and bandwidth data.

## Signals that still work

| Signal | Tool | What it cannot see |
|---|---|---|
| Time per function | `perf record -e cpu-clock` | why the time is spent |
| Instructions per function, exact call counts | `valgrind --tool=callgrind` | time, kernel work, contention between cores |
| Simulated L1 and last-level misses | callgrind `--cache-sim=yes` | prefetching, out-of-order overlap, other cores |
| System calls | `strace -f -c` | their cost: tracing slows every call, so use the counts only |
| Frequency cross-check | calibrated dependency loop | clock changes during the actual workload |

### Count only the hot path

Example cache geometry only. Replace it with target-specific values.

```bash
valgrind --tool=callgrind --collect-atstart=no --toggle-collect='<full demangled signature>' \
  --cache-sim=yes --branch-sim=yes --I1=32768,8,64 --D1=32768,8,64 \
  --LL=1048576,16,64 --callgrind-out-file=cg.out ./prog
callgrind_annotate cg.out
```

- `--toggle-collect` limits counting to the measured function and what it
  calls, so setup and the harness drop out. Match the metric boundary.
- Check cache geometry against the target. A two-level model cannot
  reproduce all levels of a real hierarchy.
- Bound instrumentation overhead and normalize over the work actually counted.
- Run the correctness check on this run too, and run the same build twice to
  see how repeatable the count is.
- If the installed Valgrind cannot read DWARF 5, build the instrumented copy with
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
| Tens or more, a handful of instructions | Possible system-call wrapper or uncounted kernel work | `strace -c` for the count, the call chain for who asks |

Read the ratio together with the function's share of time: a ratio of 5 on 1%
of the time is worth at most that 1%.

Then check the whole path, to see whether it is waiting at all:

    effective IPC = instructions per operation / (time per operation x real frequency)

Platform example only. On an Intel target one might assume a one-cycle
`dec/jnz` loop and three cycles per dependent `imul`. Check the generated
instructions, core model and actual throughput before using either. Guest
descheduling, frequency changes and user-only counts from different runs
can invalidate the estimate. Omit IPC when the assumptions fail.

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

Check repeatability on the actual fixture. A lower count may explain a
work-removal hypothesis below timing resolution. It cannot confirm a gain.

## Timing on a VM

- Match worker placement and concurrency to the target. For a single hot
  thread, consider pinning and inspect scheduling traces. For services
  preserve replica topology and traffic.
- Calibrate the [pairing design](decision-rule.md#pairing-strategy) and
  check for drift after landings. Record steal time when available.
- A matched empty loop can suggest host jitter. Correlate tail events with
  traces before assigning causes. Scope kernel costs to the measured host.

## Adding a physical machine for timing

When the VM can count instructions but times poorly, keep counting here and time
on a physical machine, even one with another operating system or CPU vendor:
[splitting the work across machines](splitting-machines.md).

## Worked example

A market-data-to-order path in a C++ trading framework, on a VMware guest with
no validated hardware counters (nominal 2.0 GHz, estimated 2.68 GHz).
Raw event `0x3c` tracked elapsed time times nominal frequency while other
raw counts stayed zero, suggesting emulation. IPC below is approximate.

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
  L2, with an IPC of 2.2, suggested investigating
  instructions spread over many string-keyed lookups. The simulator also showed
  114 instruction-cache misses per tick. Whether those cost anything is a
  front-end question, and it stays open until real counters are available.
- A later candidate measured 128 ns faster against a noise threshold of 140 ns,
  so it did not land. Counting showed 664 fewer instructions per tick (12%),
  while the same build counted twice differed by 0.04%. The expected saving was
  about 112 ns under a constant-IPC assumption. Judged on the
  interval of 32 fresh pairs it landed, at 133 +/- 18 ns.
