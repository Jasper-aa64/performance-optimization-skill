# performance-optimization

An agent skill for performance work on real code. It takes an agent from "this is
slow" to a decision backed by evidence: find where the time goes, recognize the
bottleneck, write one bounded patch per hypothesis, check correctness, and keep
the patch only if a pre-agreed measurement on fresh data confirms it. Under one
opening authorization it can keep going as a continuous line, landing each
confirmed patch and measuring the next against it until a stop rule written in
advance fires. A fresh paired comparison measures the aggregate gain.

It runs in Codex (`$performance-optimization`) and in Claude Code or any agent
that can read files. [中文说明在下面](#中文说明).

## The five steps

1. **Scope.** Diagnose, optimize, or evaluate an existing patch. Read-only
   discovery comes first. Before any build, benchmark or profiling run, write an
   experiment contract: metric and units, workload and how it differs from
   production, build configuration matching production (never an unoptimized
   default), host state, correctness checks, guard metrics such as memory and
   startup time, budget and stop conditions.
2. **Find the time.** Validate the measurement, then check architecture,
   OS and I/O, concurrency and cross-core costs, and single-core execution.
   Skip layers already ruled out. Quantify the end-to-end hotspot share.
3. **Recognize the bottleneck.** Match evidence to a bottleneck card or
   document a project-specific hypothesis. Use Roofline, TMA or on-demand
   compute and data probes where appropriate.
4. **Patch and accept.** Check correctness before timing. Screen variants,
   confirm one on fresh randomized pairs and check guards. Run risk-based
   sanitizers and change-triggered mutations before landing.
5. **Stop and verify.** Continue in one session with automatic recovery.
   A single runner records `PASS`, `FAIL` or `INFRA`. At the agreed stop,
   run full checks and compare the original and final builds on fresh pairs.

[Paper/Audit mode](SKILL.md#choose-the-evidence-mode) adds full-chain
measurement and charts, frozen exports, randomized layouts and line-wide
multiplicity accounting. [Low-Latency mode](references/low-latency.md)
is required for production low-latency, tail or cross-core claims.

## How it loads

The skill uses progressive disclosure, so an agent reads a few small files per
task instead of everything:

- Always in context: the one-sentence `description` in `SKILL.md`.
- When triggered: `SKILL.md`, which routes and holds the rules.
- On demand: `references/`, an adapter, one blog section, one bottleneck card.
- Rarely: the posts a card links to, Intel's original pattern file, raw evidence.

How-to content lives in one place, the blog; the skill only points at stable
anchors. A new bottleneck arrives as a new card file and appears in the lookup
without any change to the skill.

## Layout

```text
SKILL.md                              router and rules
agents/openai.yaml                    Codex display metadata
references/evidence.md                what evidence to gather, how to record a candidate, how to read uncertainty
references/convergence.md             rules for the final convergence chart
references/continuous-line.md         a continuous line: authorization, state and ledger, sessions, runner, hooks
references/decision-rule.md           how to decide small effects: intervals, rounds, output contents, which check runs when
references/floors.md                  on-demand compute and data probes and their limitations
references/low-latency.md             pacing, tail gates and cross-core handoff
references/virtual-machine.md         no hardware counters: combining cpu-clock samples, callgrind and strace
references/splitting-machines.md      one machine counts, another times: who does what, checks for small differences
references/windows-machine.md         reading hardware counters and timing on a physical Windows machine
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
- The measurement method behind step 4: https://github.com/Jasper-aa64/promotion-gate-audit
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

一个给 agent 用的性能优化 skill，管的是从"这段代码慢"到"有证据的结论"：找出时间花在哪，认出是哪种瓶颈，一个假设写一个有边界的补丁，先过正确性，再用事先约定、用全新数据的测量确认，确认了才收。开场一次授权，还能连续跑一条优化线：确认一个落地一个，下一个跟落地版比，直到事先写好的停线规则触发。停线后，用全新的配对测量比较初版和最终版的整体差异。

Codex 里用 `$performance-optimization` 调用；Claude Code 或其他能读文件的 agent 直接读 `SKILL.md`。

### 五步

1. **定范围。** 是诊断、优化，还是评测已有的补丁。先只读摸底；编译、跑基准、采 profile 之前，先写实验契约：指标和单位、负载及其和生产的差别、构建配置（对齐生产，不用未优化的默认构建）、机器状态、正确性检查、护栏指标（如内存、启动时间）、预算、停止条件。
2. **找时间花在哪。** 先验证测量，再排查架构、系统和 I/O、并发与跨核、单核执行。已有证据排除的层次可以跳过。量出热点在端到端指标里的占比。
3. **认瓶颈。** 根据信号查瓶颈卡片，也可以直接记录有证据支持的项目特有假设。按需使用 Roofline、TMA 或计算和数据探针。
4. **改和收。** 先验证正确性，再筛选。每个假设最多选一个版本，用全新随机配对数据确认并检查护栏。落地前按风险跑 sanitizer，按改动触发变异测试。
5. **停线和复核。** 默认在同一会话连续推进，中断后自动恢复。统一 runner 记录 `PASS`、`FAIL` 或 `INFRA`。触发停线条件后跑全套检查，重新配对测量初版和最终版。

论文或审计模式增加全链交错复测和收敛图、冻结导出、多布局随机构建及整条线的多重检验校正。要对生产低延迟、尾延迟或跨核性能下结论，必须完成低延迟模式中对应的验证。

### 怎么分层加载

用渐进式披露，一次任务只读几个小文件：

- 常驻：`SKILL.md` 头部一句话的 `description`。
- 触发后：`SKILL.md`，负责路由和规矩。
- 按需：`references/`、某个项目的适配器、博客的某一节、某一张瓶颈卡片。
- 很少用到：卡片链到的原理文章、Intel 原文、原始证据。

怎么做的内容只放博客一处，skill 只指向稳定的锚点。以后加一种瓶颈，只多一个卡片文件，查找表自动带上，skill 不用改。

### 目录

```text
SKILL.md                              路由和规矩
agents/openai.yaml                    Codex 里显示的名字和默认提示
references/evidence.md                要收集哪些证据、候选怎么登记、不确定性怎么读
references/convergence.md             最终收敛图的规矩
references/continuous-line.md         连续优化线：开场授权、状态和台账、会话、runner、钩子
references/decision-rule.md           小改动怎么判：置信区间、轮数、逐项比对输出内容、哪道检查什么时候跑
references/floors.md                  按需使用的计算和数据探针及其局限
references/low-latency.md             到达节奏、尾延迟和跨核交接检查
references/virtual-machine.md         开发机是虚拟机、没有硬件计数器时，怎么结合 cpu-clock 采样、callgrind 和 strace
references/splitting-machines.md      一台数指令、另一台计时：谁干什么，小差值算数之前要查什么
references/windows-machine.md         在 Windows 物理机上读硬件计数器和计时
scripts/render_convergence_chart.py   不依赖第三方库的收敛图出图脚本，带测试
scripts/line_state.py                 管 state.json、ledger.jsonl 和限长摘要的参考脚本，带测试
scripts/windows/                      Windows 上读硬件计数器的小工具（pmc.cpp），和检验它的已知答案程序（ctl.cpp）
```

### 安装

- Codex：把仓库克隆到 `~/.codex/skills/performance-optimization`，或者把这个路径链接到一份克隆。
- Claude Code：同样放到 `~/.claude/skills/performance-optimization`，或者让会话直接读 `SKILL.md`。

### 适配器

skill 本身不绑项目。有自己 harness 的项目，在自己的仓库里放一份适配说明（一般从它的 AGENTS.md 链过去），写清入口、指标、正确性门、锁和结论标签；没有的话，agent 可以只读诊断；要执行，授权里得交给它一份冻结的基线包（目标版本、负载、指标、正确性门），它据此自己搭测量入口，验收过了才信数字。基线包也没有，执行前停下来说明缺什么。

### 相关链接

- perf 专题：https://jasper-aa64.github.io/zh/posts/low-latency-perf-profiling/
- 瓶颈卡片：https://jasper-aa64.github.io/zh/ref/bottlenecks/
- 第 4 步背后的测量方法：https://github.com/Jasper-aa64/promotion-gate-audit
- 瓶颈卡片的出处：https://github.com/intel/intel-performance-skills（提交 3e33aec）

### 边界

- 拿不到硬件计数器时，IPC、缓存缺失、分支失败和 c2c 都没有，skill 记下缺口，不猜；可按需用探针（`references/floors.md`）辅助判断计算和访存开销。
- 目前的卡片都是 CPU 层面的瓶颈；等待、I/O、系统调用为主的热点，回到 `SKILL.md` 里分层排查。
- "本次预算内未确认"不等于"没效果"，skill 也证明不了"已经榨干、没有可改的了"。地板只是当前设计的参照，不是证明。

### 测试

```text
python -B -m unittest discover -s scripts -v
```
