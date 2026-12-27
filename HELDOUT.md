# Held-out pairing study · 留出配对研究

**Input freeze, 2026-12-27. [INT8 calibration](CALIBRATION.md) is available.** This is a versioned analysis plan. It has no external registration ID. The existing [synthetic measurements](MATCHING.md) motivated these hypotheses and do not enter the new sample.

**2026-12-27 固定输入，已发布 [INT8 校准](CALIBRATION.md)。** 这是仓库内可追溯的分析方案，尚未在外部平台注册。旧合成题提供假设，不混入新题库。

## Reconstruct the sample · 重建样本

[Original benchmark](https://arxiv.org/abs/2406.01574) · [Pinned test file](https://huggingface.co/datasets/TIGER-Lab/MMLU-Pro/resolve/b189ec765aa7ed75c8acfea42df31fdae71f97be/data/test-00000-of-00001.parquet) · [Selector](veritas/cohort.py) · [Manifest](evidence/mmlu-pro.tsv)

- `python -m veritas.cohort` checks schema, split sizes, uniqueness and hash order offline. `python reproduce.py` also verifies LF-normalized text digests and replays the older synthetic comparison.
- To check the sample against the original file use `python -m veritas.cohort --source test-00000-of-00001.parquet` with DuckDB 2.0.1 in an isolated Python environment. The code verifies the source bytes before reading the table. No dataset Python scripts are needed.

离线命令检查字段、分组数量、唯一性和抽样次序。完整重建需另取上方指定版本的 Parquet 文件并在隔离环境使用 DuckDB 2.0.1。先核对原始文件摘要再读取数据，无需运行数据集源码。

| File / 文件 | SHA-256 |
|---|---|
| Parquet | `0e24a191921c2f453518a537a8b2117bd137e7714d4ef1565e9ba06c1ecb9ad8` |
| TSV (LF) | `037310a130a584ebdd65981d8f4854cc4eb449f28ff33f7c949a979dddc99c9d` |

The test split has 9,981 ten-option records. Require ten distinct nonempty options and a nonempty prompt after collapsing ASCII whitespace. Check key consistency, then keep the lowest eligible ID per normalized prompt. Of 9,741 survivors, order by SHA-256 of `veritas-mmlu-pro-10-v1/` followed by decimal ID, breaking ties by ID. The first 200 calibrate thresholds, the next 1,000 evaluate them. All 14 categories occur in the evaluation split. Exact deduplication cannot rule out paraphrases or pretraining exposure. Report all exclusions, with no replacements after scoring begins.

测试集中有 9,981 个十选项记录。合并 ASCII 空白字符，要求非空题干、十个互异非空选项和一致的答案字段。相同题干保留合格记录中编号最小者，余 9,741 道。按固定前缀和十进制编号的摘要排序，前 200 道用于校准，后 1,000 道用于评估，留出部分覆盖 14 个类别。这种去重无法排除改写题和预训练接触。推理开始后公开所有剔除原因，不补题。

## Locked comparison · 固定对照

1. Use the source option order. Construct a shared prompt consisting of the exact question, a newline, each option as `A. text` through `J. text` followed by a newline, then `Answer:` ending at the colon. No chat template, examples or explanations. Freeze token IDs and tokenizer revision before measuring. Append one ASCII space followed by the label together as one token and score label plus newline under conditional log likelihood. Require that full encoding agrees with the split at both boundaries. Report ineligible tokenizations and paired denominators per export. This measures a specified scoring rule. A one-step label logit alone has no paired candidate computation.
2. Start with one CPU export and its floating-point control. Before scoring the holdout, commit model and tokenizer digests, runtime, threads, hardware, prompt encoding, calibration cutoffs and the exact set of planned comparisons. Stop and revise the protocol before evaluating if tokenization or execution fails on calibration. Run a measured timing pilot before adding other model families.
3. At fixed prefix and padding, measure i < j only. One prefill, 45 pairs and one repeated pair imply 47 calls per item, 56,400 per export for one pass with calibration. Three fresh inference processes per export give 169,200 calls before separate fallback and latency measurements. No machine reboot. Log all failures and repeated-edge drift. Report each process separately. A certificate describes the measured table of one process.
4. Primary outcome is the number of **strict reference losses missed** by the fixed wheel in [MATCHING.md] per 1,000 scheduled items and per eligible item. Report reference ties, edge replay drift, strict losses, abstentions and correct-answer changes separately. Validate every guard witness and minimum by enumeration. A discrepancy stops the certificate claim. The 640 anchored wheels are sensitivity analyses. Four options have just three perfect matchings, all covered by a three-round wheel. Odd counts require a different design.
5. Secondary comparisons include independent extrema, exact guard, always recompute, and a low-margin policy following the idea in [Kasa et al., Appendix B.22](https://arxiv.org/html/2610.09111v1). For the latter, calibrate on the adjacent-schedule top-two gap using the maximum observed gap among strict losses. Route gaps at or below it to a separately measured batch-one reference. If no calibration losses occur, report the threshold as unavailable. Keep the reference fixed across policies. Measure residual disagreement with the canonical answer separately from matching instability. Count the cost of obtaining all 45 edges, including on the certified path. Report fallback fraction, total latency distribution, throughput and incorrect releases. Do not infer service cost from offline replay.
6. Report two-sided 95% binomial intervals on item proportions, paired counts in both directions, exact two-sided McNemar tests for predeclared paired binary outcomes and Holm correction within the frozen comparison family. One item contributes one pair per comparison. Report the first process as primary and the other two as restart checks. Never count schedules or restarts as independent questions.

## 中文执行口径

1. 保留原始选项顺序。题干换行，A 至 J 逐项按字母、点、空格和原文排列，每项后换行，最后接英文 Answer、英文冒号，前缀在冒号处结束。固定分词与版本，分别给空格加字母组成的单个词元及其后换行打分，检查分段编码与整体编码一致。报告不适配的题及分母。只取共同前缀的字母分数时，候选之间没有配对交互。
2. 先做一个 CPU 导出及浮点对照。留出评估前另行冻结权重、分词器、运行环境、校准阈值和比较集合。若校准时分词或执行失败，先修改方案再接触留出结果。先实测耗时再扩展模型。
3. 每题一次预填充、45 次配对、一次重复。含校准共 1,200 题，每配置每轮 56,400 次调用，三次独立进程共 169,200 次，回退和计时另算。只重建推理进程，不重启机器。记录所有失败和重复漂移，每份证书只指向当次实测表。
4. 主指标为固定轮转漏掉参考首选严格落败的题数，分别报告计划分母和有效分母。并列、漂移、弃答和正确性变化分开。穷举核查全部最差值与见证。640 套轮转作敏感性分析。四选项三轮已穷尽，奇数候选另行设计。
5. 比较独立极值、精确认证、全回退和已有低边距回退。仅在校准集取发生落败时相邻配对前两名分差的最大值为阈值，小于等于阈值时回到单条推理。校准无落败则报告阈值不可估。区分配对不稳定与偏离单条参考，成本计入全部 45 次配对，实测回退率、端到端延迟分布、吞吐和错误放行。
6. 按题报告双侧 95% 二项区间、两个方向的配对计数、预先声明的二元结果精确 McNemar 检验及同组 Holm 校正。第一轮为主分析，另外两轮核对重启噪声。调度和重复运行都不增加独立样本量。
