# Frozen paired evaluation v1 · 留出评估方案

This repository commit records the planned analysis before measuring the 1,000 evaluation questions. It follows [the input freeze](HELDOUT.md) and the INT8 and FP32 calibration runs. Calibration informed the design. No external registration or blind analysis is claimed. A protocol change requires a new version and a record of which results were available.

本仓库在测量 1,000 道留出题前固定方案。校准已用于设计，不与留出题合并，不称作外部预注册。若改方案必须另记版本和当时已知结果。

## Scope and inputs · 口径与输入

- Use all 1,000 evaluation rows in manifest order. No substitutions. Token preflight yielded 1,000 eligible prompts, 50–1,656 tokens with median 161. The [evaluation lock](evidence/evaluation-v1.json) binds the ordered descriptors, environment, collector, calibration cutoffs and this document. Only the pinned Parquet file supplies text. No evaluation answers enter inference.
- Initial host is Windows x64, i9-13900H, one process at a time, five intra-op threads, one inter-op thread, CPUExecutionProvider. Use both Qwen2.5-0.5B-Instruct exports specified in the lock. Primary run order is INT8 then FP32. Two further fresh process pairs estimate repeatability. Never pool their counts. Do not reboot the machine. New hardware or exports are separate extensions.
- Score the original question and ten original options, each answer as one space-prefixed label plus newline. For a label add its log probability at the shared prompt to the conditional log probability of newline on its branch. Keep exact rational sums of the two stored binary64 numbers. This is a scoring-path audit. Question answering accuracy requires a separate join to the source answer key by ID.

按题单顺序全部纳入，无替补。词元预检 1,000 道通过，长度 50 至 1,656，中位数 161。每进程只使用一种导出。主轮先 INT8 后 FP32，重开两轮进程核对漂移。单独报告每轮，禁止重启电脑。题目与选项顺序保持原状。得分为字母及其后换行的两项对数概率之和。模型不读取答案，正确性需在评分冻结后单独对账。

## One item · 单题

1. Prefill the shared prefix once. Create one batch-one continuation for each of ten labels. Create all 45 batch-two continuations with smaller index first. Forward pair order on odd item numbers, reverse on even numbers. Repeat the first measured pair. Run the ten solos before pairs on odd items, after on even items. There are 57 model calls per item and 57,000 per complete process. All policies share the resulting evidence.
2. Define the initial winner using adjacent pairs AB, CD, EF, GH, IJ. Use the lowest original index for ties, including solo. Record ties separately. A loss requires a **strictly** higher rival in at least one of 945 perfect matchings. Check every minimum and witness against independent integer enumeration. A zero minimum leads to abstention. A missed loss requires strict loss and no such loss in the nine schedules from the fixed wheel starting at A through J. This is the primary descriptive endpoint. The 640 anchored wheels measure sensitivity.
3. For each export compare adjacent (no fallback), full (always use solo), independent extrema (fallback when bound ≤ 0), exact guard (fallback when minimum ≤ 0), and margin (fallback when adjacent gap ≤ the export's calibration maximum among losses). If the cutoff was unavailable omit this export's margin policy and report why. On fallback use the measured solo winner. Otherwise retain the adjacent winner. Define an exposed loss as releasing a matching-vulnerable adjacent winner. Define disagreement as the policy decision differing from solo. Record ties, exposure, disagreements, routes and correct-to-incorrect / incorrect-to-correct transitions separately.
4. Keep paired and solo timings separate. Per-item stage timings include host work. Each full record includes a repeated pair and all solo calls. The observations do not estimate serving latency under each policy. Any deployment speed comparison requires a new timed run with policy-specific execution and resource controls.

单题先预填充，再量十条单行续写和 45 对固定方向的双行续写，复测首对。奇数题先单行，偶数题先双行。基准首选取相邻配对最高分，并列时取最小编号并记录。严格落败要求至少一种合法调度存在更高分对手。主描述指标是固定九轮漏检的题数，640 套轮转作敏感性分析。独立极值下界和精确最差边距非正时回退，低边距组按各自校准阈值判断。始终回退和从不回退作对照。分别统计配对风险、偏离单条参考、回退次数、并列和正确性变化。分段时间含主机工作，不代替真实策略上线计时。

## Paired tests · 配对检验

Use only aligned primary-run items. Report counts divided by the planned 1,000 and the number valid. For the fixed-wheel miss fraction and strict losses, report two-sided 95% Clopper–Pearson intervals. For the following five binary comparisons use exact two-sided conditional McNemar tests with Holm adjustment in a single family at 0.05. The unit is a question. No separate hypothesis tests on rotations, categories or restarts.

| A | B | Event / 事件 |
|---|---|---|
| INT8 | FP32 | Strict loss / 严格落败 |
| INT8 | FP32 | Fixed-wheel miss / 固定轮转漏检 |
| INT8 independent range | INT8 exact guard | Routed to solo / 回退 |
| INT8 fitted margin | INT8 exact guard | Routed to solo / 回退 |
| INT8 fitted margin | INT8 exact guard | Policy disagrees with solo / 决策偏离单条参考 |

Report both discordant counts b and c. Set d = b+c and Δ = (b−c)/n. The null standard error is √d/n. Also report the sample standard error √((d−(b−c)²/n)/(n(n−1))). Exact p is twice the smaller binomial tail capped at 1, with p = 1 at d = 0. Near-duplicate wording and a filtered deterministic sample limit population inference.

仅主轮逐题配对。两侧分歧计数分别报告，明确区分零假设下标准误与样本标准误。上表五项组成一个检验族，统一按 Holm 法校正。轮转、题型和重启不另做显著性筛选。筛选后的固定题集可能存在相似题。

## Failure and replay · 失败与复算

Reject a changed artifact, token digest, mutated cache, invalid probability, nonidentical repeated pair, duplicate or missing item. Preserve any partial directory, reason and item count. Do not impute, append earlier records to a fresh process or silently replace a failed primary with a restart. A failed process requires a separately recorded new attempt. Only full verified pairs of primary processes enter the five tests. Calibration and checksums can be replayed without any evaluation outputs.

```sh
python reproduce.py
python -m veritas.heldout collect --source test-00000-of-00001.parquet --root models --name qwen --run primary --output runs/int8-1
python -m veritas.heldout verify runs/int8-1 --export int8-1.jsonl
```

Use the dependencies and artifact layout in [CALIBRATION.md](CALIBRATION.md), with model.onnx as well for `--name fp`. Put a file named STOP inside the process directory or its parent to stop between items. Use a separate path for every attempt. Verification checks collection integrity before statistical analysis.

原始文件或词元变更、缓存变化、重复分数漂移、漏题等均停止。记录失败原因与已完成数量。新进程使用新目录，禁止拼接。仅完整核验后才允许统计。需要中止时在进程目录或上一级放置 STOP 文件。

Run `python -m veritas.evaluation_audit int8-1.jsonl fp32-1.jsonl` after both processes verify. Use `--source test-00000-of-00001.parquet` to join correctness by ID. The command rejects mixed run names and only runs the test family on the primary pair.
