# PerfHone literature

Supplemental [companion paper and audit](https://github.com/Jasper-aa64/promotion-gate-audit).
The primary references below can be used independently.

Each arrow maps a source to its use in PerfHone. Thresholds and workflow limits are project decisions. arXiv years refer to the linked revisions.

## Measurement and layout

- Mytkowicz et al. (ASPLOS 2009). [Producing Wrong Data Without Doing Anything Obviously Wrong!](https://web.eecs.umich.edu/~weimerw/2022-481F/readings/producing-wrong-data.pdf) → Control setup bias before interpreting a paired gain.
- Curtsinger & Berger (ASPLOS 2013). [STABILIZER: Statistically Sound Performance Evaluation](https://plasma-seminar.github.io/readings/p219-curtsinger.pdf) → Randomize layouts for source claims. SHA-256 deduplication only identifies identical binaries.
- Kalibera & Jones (ISMM 2013). [Rigorous Benchmarking in Reasonable Time](https://kar.kent.ac.uk/33611/) → Allocate repetitions across builds and runs within builds.
- Chen et al. (2026, arXiv:2607.01211v2). [Are Performance-Optimization Benchmarks Reliably Measuring Coding Agents?](https://arxiv.org/abs/2607.01211v2) → Replay reference changes and restrict claims to validated workloads and hosts.
- P. I. Good (Springer, 2005). *Permutation, Parametric, and Bootstrap Tests of Hypotheses*. Background for permutation tests in the companion audit.

## Build and layout optimization

- Panchenko et al. (CGO 2019). [BOLT: A Practical Binary Optimizer for Data Centers and Beyond](https://arxiv.org/abs/1807.06735) → Sample-guided post-link optimization of an existing binary.
- Shen et al. (ASPLOS 2023). [Propeller: A Profile Guided, Relinking Optimizer for Warehouse-Scale Applications](https://research.google/pubs/propeller-a-profile-guided-relinking-optimizer-for-warehouse-scale-applications/) → Profile-guided relinking with basic block sections.
- [GCC optimization options](https://gcc.gnu.org/onlinedocs/gcc/Optimize-Options.html) → Local alignment flags and profile-driven transformations. The [phase order](decision-rule.md#build-and-layout-optimization) is an engineering suggestion.

## Noise and sequential

- [B4] Bulej et al. (2020, arXiv:2001.05811v2). [Duet Benchmarking: Improving Measurement Accuracy in the Cloud](https://arxiv.org/abs/2001.05811v2) → Evaluate synchronized parallel comparisons and relative performance on shared hosts. Verify interference, placement, estimator and sensitivity locally.
- [B5] Freischuetz et al. (2025, arXiv:2503.01801v2). [TUNA: Tuning Unstable and Noisy Cloud Applications](https://arxiv.org/abs/2503.01801v2) → Unstable-configuration detection and ML denoising motivate validated screening feedback only. Preserve raw data and independent confirmation. The configurable same-baseline noise probe is a separate local policy.
- Howard et al. (2026, arXiv:1810.08240v10). [Time-uniform, nonparametric, nonasymptotic confidence sequences](https://arxiv.org/abs/1810.08240v10) → Time-uniform coverage requires a valid process for the chosen observations.
- Ramdas et al. (2022, arXiv:2009.03167v3). [Admissible anytime-valid sequential inference must rely on nonnegative martingales](https://arxiv.org/abs/2009.03167v3) → An exponential e-process needs its conditional moment bound to hold throughout the run.
- Tian & Ramdas (2020, arXiv:1910.04900v2). [Online control of the familywise error rate](https://arxiv.org/abs/1910.04900v2) → Budget the risk of any false landing across adaptive hypotheses in Paper/Audit.
- Xu & Ramdas (2023, arXiv:2311.06412v1). [Online multiple testing with e-values](https://arxiv.org/abs/2311.06412v1) → e-LOND controls FDR. It cannot supply the line-wide FWER claim.

Core fixes Fast/Fine pair counts. Opening A/A estimates noise for sizing. Treating that estimate as a known upper bound after drift can invalidate an e-value. A host probe cannot restore the bound. Repeated looks within one test and repeated hypotheses across a line need separate justification.

## Correctness and testing

- Lopes et al. (PLDI 2021). [Alive2: Bounded Translation Validation for LLVM](https://pldi21.sigplan.org/details/pldi-2021-papers/5/Alive2-Bounded-Translation-Validation-for-LLVM) → Use bounded LLVM IR refinement on supported pure rewrites. Equivalence requires both directions. Timeout, unsupported operations and cases outside bounds remain inconclusive.
- Petrović et al. (2021, arXiv:2102.11378v2). [Practical Mutation Testing at Scale](https://arxiv.org/abs/2102.11378v2) → Limit mutants by change and relevance. Build failures and timeouts supply no evidence of detection.
- Denisov & Pankevich (2019, arXiv:1908.01540v1). [Mull it over: mutation testing based on LLVM](https://arxiv.org/abs/1908.01540v1) → For compatible C/C++ Clang/LLVM projects, supplement behavioral anchors. The [Mull project](https://github.com/mull-project/mull) does not establish native Rust support.
- Mull documentation. [Incremental mutation testing](https://mull.readthedocs.io/en/latest/IncrementalMutationTesting.html) → Select changed lines against the actual base and retain checks for indirect effects. PerfHone classifies mutation build errors, timeouts and framework failures as `INFRA`.
- Liang et al. (2026, arXiv:2608.19626v1). [Auditing and Decomposing Feedback-Driven Evolution in LLM Test Generation under the Oracle Problem](https://arxiv.org/abs/2608.19626v1) → Compare test feedback with resampling and placebo controls. Audit whether the oracle observes the fault.
- Li et al. (2026, arXiv:2604.04580v1). [Beyond Fixed Tests: Repository-Level Issue Resolution as Coevolution of Code and Behavioral Constraints](https://arxiv.org/abs/2604.04580v1) → Agent-CoEvo jointly evolves code and tests. Freeze protected behavior and separate baseline repairs here.
- Ludwig et al. (2026, arXiv:2607.04058v2). [Kaizen: Metamorphic Fuzzing and Differential Testing for LLM-Translated HPC Applications](https://arxiv.org/abs/2607.04058v2) → Use differential and metamorphic checks. PerfHone adds same-key event templates and hit floors for stateful paths.

## Profiling and search

- Williams et al. (Communications of the ACM, 2009). [Roofline: An Insightful Visual Performance Model for Multicore Architectures](https://aiichironakano.github.io/cs596/Williams-Roofline-CACM09.pdf) → Compare operational intensity with compute and bandwidth limits.
- Yasin (ISPASS 2014). [A Top-Down Method for Performance Analysis and Counters Architecture](https://ieeexplore.ieee.org/document/6844459/) → Use TMA to classify on-CPU bottlenecks when counters support it.
- Deng et al. (2026, arXiv:2607.19653v1). [PerfAgent: Profiler-Guided Iterative Refinement for Repository-Level Code Optimization](https://arxiv.org/abs/2607.19653v1) → Summarize hotspot share, instruction and inlining changes, then verify the proposed cause.
- Gai et al. (2026, arXiv:2606.26453v2). [Optimizing CUDA like a Human: Micro-Profiling Tools as Expert Surrogates for LLM-Based GPU Kernel Optimization](https://arxiv.org/abs/2606.26453v2) → KernelPro guides probe selection with profiling. GPU results cannot validate a CPU search policy.
- Koch et al. (2026, arXiv:2605.18397v2). [Duet Instrumentation: An Agentic Approach to Improving Sensitivity in Cloud Service Benchmarking](https://arxiv.org/abs/2605.18397v2) → Rank edits with local instrumentation and confirm on full uninstrumented binaries.
- Novikov et al. (2025, arXiv:2506.13131v1). [AlphaEvolve: A coding agent for scientific and algorithmic discovery](https://arxiv.org/abs/2506.13131v1) → Evaluator-guided exploration motivates diverse candidates and fusion. Beam width, atomic two-step edits and a single landed chain are [local choices](continuous-line.md#search-strategy).
- Qian et al. (2026, arXiv:2604.14345v6). [PAC-CF: Calibrating Irreversible Frontier Pruning in LLM-Guided Search](https://arxiv.org/abs/2604.14345v6) → Record failed premises and costs. A failed implementation alone cannot justify permanent pruning. Share failure evidence across branches and test selected or fused changes independently.

## Guards and benchmarks

- Sarıkayak et al. (2026, arXiv:2606.25530v2). [SWE-Opt: A Benchmark for Evaluating LLMs on Performance-Oriented Repository-Level Optimization](https://arxiv.org/abs/2606.25530v2) → Measure peak and time-weighted memory. The relative allowance and byte floor are project choices.
