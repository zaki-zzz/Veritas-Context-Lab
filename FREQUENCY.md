# How often does the leader lose? · 首选有多常落败？

[Inspect all 945 matchings](https://zaki-zzz.github.io/Veritas-Context-Lab/stability/?lang=en&item=62) · [逐个检查第 62 题的 945 套配对](https://zaki-zzz.github.io/Veritas-Context-Lab/stability/?lang=zh&item=62)

**The fixed wheel missed 27 of 104 vulnerable questions. Those questions accounted for 924 of 31,143 losing schedules across the 200 INT8 items.** The first fraction (25.96%) weights each vulnerable question equally. The second (2.97%) weights each losing question–matching combination equally. Finding a counterexample and measuring its frequency answer different questions.

**固定九轮漏掉了 104 道可落败题中的 27 道。这些题只占全部落败组合的 2.97%。** 前者按题计，后者给每个落败的“题目与配对方案”组合相同权重。第 1 题的首选 E 在 945 种方案中有 15 种严格落败。第 62 题的首选 B 有 135 种，约占七分之一。固定九轮都没发现。

[Winner changes and correctness · 换首选与改变对错](CHOICE-COVERAGE.md)

## Reproduce · 复算

~~~sh
python reproduce.py
python -m veritas.loss_frequency
~~~

The first command checks both archived exports against the committed counts, including an independent integer enumeration for every item. The second emits the counts per item. Use Python 3.10+ from a clean checkout. No model, prompts, or network are needed. [Scores, checksums and traces](CALIBRATION.md) · [Code](veritas/loss_frequency.py) · [Regression tests](tests/test_loss_frequency.py).

第一条命令核对两个归档与逐题穷举结果。第二条输出每题的严格胜、负、并列及九轮落败次数。序号从 1 开始，候选编号从 0 开始。只需 Python 3.10 以上版本。

| Same 200 calibration items / 同一组校准题 | INT8 | FP32 |
|---|---:|---:|
| Questions with a strict loss / 至少一次严格落败 | 104 | 0 |
| Of those, no strict loss in the fixed wheel / 九轮漏检 | 27 | 0 |
| Losses over all item–matching combinations / 全组合落败 | 31,143 / 189,000 | 0 / 189,000 |
| Losses among the 1,800 wheel observations / 九轮实际落败 | 304 / 1,800 | 0 / 1,800 |
| Losses on questions the wheel missed / 漏检题中的落败 | 924 / 25,515 | — |
| Leader tied at the top / 首选在最高分并列 | 0 | 0 |

The overall proportions look similar (16.48% on all schedules and 16.89% on the wheel), yet the wheel never exposes a loss on 27 items. Restricting the denominator to those 27 items gives 924 / (27 × 945) = 3.62%. Twelve attain the smallest possible positive count. Only one exceeds 10%.

全体配对与九轮的总体落败率接近，逐题结果仍有差距。在被遗漏的 27 题内，均匀选一题和一套方案的落败比例为 3.62%。其中 12 题达到最小正次数，只有一题超过 10%。

| Losing schedules per missed item / 每题落败次数 | 15 | 30 | 45 | 60 | 84 | 135 |
|---|---:|---:|---:|---:|---:|---:|
| Missed items / 漏检题数 | 12 | 7 | 3 | 3 | 1 | 1 |

## Why at least 15? · 最少为何是 15 次？

Fix the adjacent-pair leader. Its score depends on the partner. If another candidate beats it, fixing the leader's pair and the rival's pair preserves the loss. Two disjoint forced pairs leave six vertices, with 5 × 3 × 1 = 15 completions. A rival on the same edge leaves eight vertices and 105 completions. Different witnesses can overlap, so adding those counts directly would double-count matchings.

固定首选后，只要保留让首选落败的两条互不相交的边，余下六人的 15 种配对都能保留这个反例。若胜者恰好与首选同组，固定一条边即可，有 105 种补全。一个完整配对可以包含多位胜者，直接逐对手相加会重复计数。

For each partner, condition on the leader's score. If the partner does not beat it, retain each remaining edge on which neither endpoint beats that score. Count perfect matchings in the resulting graph by pairing the first remaining vertex, recursing on the rest and caching subproblems. Summing over partners counts the complement of strict loss. Requiring every rival to score strictly below the leader counts strict wins. Their difference gives top ties. The count can take exponential time and is capped at 16 candidates. The [quadratic test](MATCHING.md) still suffices for existence alone.

逐个固定搭档和首选得分。搭档得分不高于首选时，保留其余两端均不超过该分数的边，递归统计这些边能组成多少完整方案。对搭档求和得到未严格落败的次数。把条件收紧到严格小于即可数出严格胜出，二者相减得到并列。精确计数最坏为指数时间，工具限 16 个候选。只需知道能否落败时可用平方时间的检查器。

## Interpretation · 解释范围

For an item losing on L of 945 matchings, nine independent uniform draws with replacement miss every loss with probability (1 − L/945)⁹. Summing this over the 104 vulnerable items gives 32.27 expected missed questions. Such draws can repeat edges. The observed fixed wheel uses every edge once. This expectation is a reference scenario, with no claim of equal collection cost or optimality.

本次是对公开校准数据的事后分析。每题固定 45 对分数、每对内的顺序和“字母加换行”的评分路径。均匀调度只是假设。九次独立有放回抽样可重复某些边，期望漏检 32.27 题。实际固定轮转每条边恰用一次。没有测线上队列分布或答题准确率。189,000 个组合共享 200 道校准题的分数，不能当成独立样本。千题留出方案未变。

This is a retrospective calibration analysis with a fixed orientation for each measured pair, scoring the label plus newline. Uniform schedules are a hypothetical distribution. The 189,000 combinations share scores within 200 questions. They cannot establish serving incidence, correctness or independent sample size. The [held-out protocol](EVALUATION.md) is unchanged.

Prior work checked 2026-12-27. [Abbas et al.](https://arxiv.org/html/2611.32848v1) compare batch arrangements. [Perfect matching counts](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ICALP.2026.138) have a substantial literature. Our earlier [calibration replay](https://github.com/zaki-zzz/Veritas-Context-Lab/blob/84c5bbf/veritas/calibration_report.py) already enumerates schedules. This analysis measures how much loss frequency is concentrated on questions missed despite complete pair coverage.

相关工作已覆盖批次变化、完全匹配计数。原校准程序已能枚举全部方案，本次新增逐题频率与独立计数核对。
