# PerfHone 0.1 (`perf-hone`)

A self-contained agent skill for finding bottlenecks, optimizing source and
builds, or evaluating an existing patch in any language. Search can branch.
Only a separately confirmed, verified change advances the single baseline.
A project runner executes the plan and can resume it across sessions.

It runs in Codex (`$perf-hone`) and in Claude Code or any agent
that can read files. [中文说明在下面](#中文说明).

## The five steps

1. **Scope.** Agree on permitted changes, generation policy, workload, target
   build, resources, metrics, guard tolerances, budget and stops. Record actual
   generation provenance and respect user and project restrictions.
2. **Diagnose.** Calibrate with A/A and a known slowdown. Trace time to a
   measured bottleneck. Use Beam with cheap predictive screens, a single chain
   near resolution, or an atomic prep plus dependent change.
3. **Check.** Match the oracle to behavior. Combine event sequences, anchors,
   property, numerical or concurrency checks and applicable LLVM tools.
4. **Measure.** Choose serial AB/BA, validated Duet or blocked comparisons.
   Keep raw data. TUNA-style feedback only ranks candidates. Confirm the winner
   on fresh fixed-size data against the latest landing and check guards.
5. **Verify.** Separate source gains under a frozen build from build and layout
   gains under frozen logic. Recheck the exact tree and measure original versus
   final independently. Only full-chain remeasurement supports a chart.

[Paper/Audit](SKILL.md#choose-the-evidence-mode) adds dependency snapshots,
layout randomization and line-wide inference. Apply [low-latency checks](references/low-latency.md)
to production tail or cross-core claims.

## How it loads

Start with [SKILL.md](SKILL.md). Follow the relevant guides and project adapter.
The blog and vendor cards below are optional background. No external knowledge
base is required for the workflow.

## Layout

```text
SKILL.md                              router and rules
agents/openai.yaml                    Codex display metadata
references/evidence.md                what evidence to gather, how to record a candidate, how to read uncertainty
references/literature.md              sources by mechanism and limits of the evidence
references/convergence.md             rules for the final convergence chart
references/continuous-line.md         a continuous line: authorization, state and ledger, sessions, runner, hooks
references/decision-rule.md           pairing, selection, correctness, guards and build optimization
references/floors.md                  on-demand compute and data probes and their limitations
references/low-latency.md             pacing, tail gates and cross-core handoff
references/virtual-machine.md         no hardware counters: combining cpu-clock samples, callgrind and strace
references/splitting-machines.md      routing by capability and matched comparisons
references/windows-machine.md         reading hardware counters and timing on a physical Windows machine
scripts/decision_check.py             pure rule checks for branches, costs, noise, artifacts and correctness
scripts/test_*.py                     standard-library unit and persistence integration tests
scripts/render_convergence_chart.py   dependency-free SVG renderer for that chart, with tests
scripts/line_state.py                 reference helper for state.json, ledger.jsonl and capped summaries, with tests
scripts/windows/                      counter reader for Windows (pmc.cpp) and its known-answer programs (ctl.cpp)
```

## Install

- Codex: clone this repository to `~/.codex/skills/performance-optimization`,
  or link that path to a clone.
- Claude Code: the same under `~/.claude/skills/performance-optimization`, or
  point the session at `SKILL.md`.

## Adapters

The helpers never schedule, rank, run or approve experiments. The runner
enforces leases, budget, execution, recovery and the statistical decision.
See [implementation boundaries](KNOWN_GAPS.md).

The skill is project-agnostic. A project with its own harness keeps an adapter
note in its own repository, usually linked from its AGENTS.md, describing its
entrypoints, metric, correctness gate, locks and verdict labels. Without one the
agent may still diagnose read-only. To execute, it needs the adapter or an
authorization that hands over a frozen baseline package (target build, workload,
metric, correctness gate), from which it builds its own measurement entry and
accepts it before trusting a number. With neither, it stops before execution and
states the gap.

## Related

- Perf special: https://jasper-aa64.github.io/posts/low-latency-perf-profiling/
- Bottleneck cards: https://jasper-aa64.github.io/ref/bottlenecks/
- [Companion paper and research overview](https://github.com/Jasper-aa64/promotion-gate-audit) · [Literature by mechanism](references/literature.md)
- Source of the bottleneck patterns: https://github.com/intel/intel-performance-skills (commit 3e33aec)

## Limits

- Without hardware counters, IPC, cache-miss, branch-miss and c2c readings are
  unavailable. Record the gap. Optional [probes](references/floors.md)
  can help separate computation from data waits.
- The cards focus on CPU-level patterns. For waits and I/O see the
  [diagnostic funnel](SKILL.md#choose-the-diagnostic-path).
- "Unconfirmed within this budget" does not mean "no effect", and the skill
  cannot certify that nothing is left to gain. The floors are a reference for
  the current design, not a proof.

## Tests

```text
python -B -m unittest discover -s scripts -v
```

---

## 中文说明

PerfHone 是适用于不同语言和业务的独立技能，用来诊断瓶颈、优化源码和构建，或评测已有补丁。探索可以分支，只有独立确认并通过验证的候选才能推进唯一的验收基线。项目执行器负责实际运行，支持跨会话恢复。

Codex 里用 `$perf-hone` 调用；Claude Code 或其他能读文件的 agent 直接读 `SKILL.md`。

### 五步

1. **定范围。** 约定可改范围、生成授权、负载、目标构建、资源、指标、护栏容差、预算和停止条件。遵循用户与项目的授权，记录实际生成来源。
2. **诊断和搜索。** 用 A/A 和已知减速校准入口，定位瓶颈。代理便宜且可靠时可用 Beam，收益接近分辨率时用单链。前置重构和依赖它的改动可合并验收。
3. **验证正确性。** 根据可观察行为组合关联事件、行为锚点、属性测试、数值误差和并发检查，按工具链选用 LLVM 工具。
4. **测量。** 按环境选择串行 AB/BA、经过验证的 Duet 或分块对照。保留原始数据，TUNA 式反馈只用于筛选。胜者对当前基线用全新固定样本确认，同时检查护栏。
5. **复核。** 冻结构建测源码收益，再冻结逻辑测构建与布局收益。复核最终版本，独立比较初版与最终版。画收敛图需要全链复测。

[论文或审计模式](SKILL.md#choose-the-evidence-mode)增加依赖快照、随机布局和整条线的多重检验控制。生产尾延迟或跨核结论需要[低延迟检查](references/low-latency.md)。

### 怎么分层加载

从 [SKILL.md](SKILL.md) 进入，按场景读取参考文档和项目适配说明。博客和厂商卡片只供扩展阅读，技能自身包含完整流程。

### 目录

```text
SKILL.md                              路由和规矩
agents/openai.yaml                    Codex 里显示的名字和默认提示
references/evidence.md                要收集哪些证据、候选怎么登记、不确定性怎么读
references/literature.md              各项机制对应的文献及证据边界
references/convergence.md             最终收敛图的规矩
references/continuous-line.md         连续优化线：开场授权、状态和台账、会话、runner、钩子
references/decision-rule.md           配对、筛选、正确性、护栏和构建优化
references/floors.md                  按需使用的计算和数据探针及其局限
references/low-latency.md             到达节奏、尾延迟和跨核交接检查
references/virtual-machine.md         开发机是虚拟机、没有硬件计数器时，怎么结合 cpu-clock 采样、callgrind 和 strace
references/splitting-machines.md      按机器能力分配任务，在匹配条件下比较
references/windows-machine.md         在 Windows 物理机上读硬件计数器和计时
scripts/decision_check.py             分支、成本、噪声、产物和正确性结果的纯规则检查
scripts/test_*.py                     标准库单元测试及持久化集成测试
scripts/render_convergence_chart.py   不依赖第三方库的收敛图出图脚本，带测试
scripts/line_state.py                 管 state.json、ledger.jsonl 和限长摘要的参考脚本，带测试
scripts/windows/                      Windows 上读硬件计数器的小工具（pmc.cpp），和检验它的已知答案程序（ctl.cpp）
```

### 安装

- Codex：把仓库克隆到 `~/.codex/skills/performance-optimization`，或者把这个路径链接到一份克隆。
- Claude Code：同样放到 `~/.claude/skills/performance-optimization`，或者让会话直接读 `SKILL.md`。

### 适配器

脚本不负责调度、排名、实验执行或验收裁决。资源租约、预算执行、恢复和统计判定由项目执行器负责，详见[实现边界](KNOWN_GAPS.md)。

skill 本身不绑项目。有自己 harness 的项目，在自己的仓库里放一份适配说明（一般从它的 AGENTS.md 链过去），写清入口、指标、正确性门、锁和结论标签；没有的话，agent 可以只读诊断；要执行，授权里得交给它一份冻结的基线包（目标版本、负载、指标、正确性门），它据此自己搭测量入口，验收过了才信数字。基线包也没有，执行前停下来说明缺什么。

### 相关链接

- perf 专题：https://jasper-aa64.github.io/zh/posts/low-latency-perf-profiling/
- 瓶颈卡片：https://jasper-aa64.github.io/zh/ref/bottlenecks/
- [配套论文与研究概览仓库](https://github.com/Jasper-aa64/promotion-gate-audit) · [按机制查文献](references/literature.md)
- 瓶颈卡片的出处：https://github.com/intel/intel-performance-skills（提交 3e33aec）

### 边界

- 拿不到硬件计数器时，IPC、缓存缺失、分支失败和 c2c 都没有，skill 记下缺口，不猜；可按需用探针（`references/floors.md`）辅助判断计算和访存开销。
- 目前的卡片都是 CPU 层面的瓶颈；等待、I/O、系统调用为主的热点，回到 `SKILL.md` 里分层排查。
- "本次预算内未确认"不等于"没效果"，skill 也证明不了"已经榨干、没有可改的了"。地板只是当前设计的参照，不是证明。

### 测试

```text
python -B -m unittest discover -s scripts -v
```
