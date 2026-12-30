# Nine rounds missed 104 of 503 vulnerable decisions

**同一批 1,000 道题，固定九轮漏了 104 道。** INT8 的 503 道题存在首选严格落败的配对，FP32 对照为 0 道。这里的落败是另一候选得分严格更高。它可以发生在两个错误答案之间。

[Protocol · 冻结方案](EVALUATION.md) · [INT8](evidence/primary-qwen.jsonl) · [FP32](evidence/primary-fp.jsonl) · [Counts · 完整计数](evidence/primary-summary.json)

## Why 14 routes disappeared · 为什么少回退 14 题

[Offline replay](fallback.html) · [Source](veritas/fallback_witnesses.py)

On primary item 473, B reaches its minimum with D, and C reaches its maximum with B.
The bound combines these scores to give −0.02730 nat. A matching uses B once.
The true minimum across 945 schedules is +0.30058 nat. All 14 disagreements
have this incompatibility. Seven selected rival extrema use the leader as partner,
four selected leader minima use the rival and three share a third choice.
All 14 adjacent choices match the one-row choice. Neither rule changes the
final answer relative to the other on these 1,000 items. Routing drops 1.4
percentage points. As an independent bound cannot exceed the feasible minimum,
the routing sets are nested by construction. Treat the prespecified paired
test below as a protocol record and focus on the size of the reduction.

独立界比可行最差值更低或相等，只有前者可能多回退。第 473 题中，B 的最低分
要求与 D 配对，C 的最高分却要求占用 B。检查 945 种调度后，B 至少仍领先
0.30058 nat。14 道分歧题的相邻配对首选均与单条计分相同。这里报告按题的
回退率差，未测服务速度。运行 `python -m veritas.fallback_witnesses evidence/primary-qwen.jsonl`
可从固定主轮归档重新生成页面内的数据。

## Primary held-out results

On each of the [1,000 held-out MMLU-Pro questions](HELDOUT.md), the initial leader is the highest-scoring label under AB, CD, EF, GH and IJ. Among tied leaders, the earliest label in the original option order wins. A strict loss means that a rival scores higher in at least one of the 945 possible pairings. This comparison uses the [joint score for the label and newline](EVALUATION.md).

A strict loss was possible on 503 INT8 questions (50.3%, exact 95% interval 47.15–53.44%). The fixed nine rounds missed 104 of those 503 cases. Relative to all 1,000 questions, that is 10.4% (exact 95% interval 8.58–12.46%). Both counts measure changes in the leading label. The answer key is used separately for the accuracy comparisons below.

None of the FP32 leaders admitted a strict loss on these same items (0/1,000, upper 95% endpoint 0.37%). Across the 640 anchored rotations, INT8 misses ranged from 80 to 123.

初始轮按 AB、CD、EF、GH、IJ 配对，选出字母和换行联合得分最高的选项，并列时取原顺序靠前者。把每题的 45 对实测分数重组成 945 种排法后，有 503 道题能让初始首选严格落败。固定九轮在这 503 题里漏掉了 104 题，占全部 1,000 题的 10.4%。答题正确率另用标准答案核对。

The exact guard routed 503 items to one-row evaluation. Independent extrema routed 517, with 14 additional routes and none unique to the guard (Holm-adjusted p = 0.000244). Each policy released zero leaders with a strict losing matching, yet each disagreed with the single-row decision on two items. Stability over matchings does not imply equivalence to a different batch size.

The fitted cutoff routed 835 items, including 336 left alone by the guard. It left four vulnerable leaders exposed but matched every one-row choice on this sample. The paired difference in disagreement with one-row evaluation was inconclusive (two discordant pairs, adjusted p = 0.5). The INT8 adjacent schedule answered 131 questions correctly. Every evaluated fallback policy with any routing answered 135 correctly, with 18 gains and 14 losses. FP32 answered 159. The low accuracy, fixed scoring of a letter followed by a newline and the collection of every branch preclude general accuracy or serving-speed conclusions.

The full table gives both standard errors, discordant counts, exact tests and adjustments. Independent primary verification used integer enumeration, endpoint checks on a one-part-per-million grid and all 31 intersections of the five planned contrasts. Restart observations are kept separate.

## Reproduce · 复算

```sh
python -B reproduce.py
python -B -m veritas.primary_replay --source ../test-00000-of-00001.parquet
```

The first command replays archived scores offline and checks aggregate arithmetic. The second uses the [pinned MMLU-Pro file](HELDOUT.md), DuckDB 2.0.1 and fsspec 2026.9.0 to verify all answer transitions. Raw prompts and answer keys stay outside the repository. Both processes completed with no missing questions. Starting order was INT8 then FP32, one CPU process at a time.

第一条命令离线重算分数与统计关系，第二条命令使用固定版本原题库逐题核对对错变化。两份记录完整，没有补题。独立极值比精确边距多回退 14 次。两种策略都放行了两道与单条推理首选不同的题，配对空间内的稳定性保证不能外推到其他批大小。拟合阈值虽与单条决策完全一致，仍放行了 4 道在配对空间中可能落败的题。

## Prior work · 查重 2026-12-27

[Abbas et al.](https://arxiv.org/abs/2611.32848) examined batch effects in quantized evaluation. [Kasa et al.](https://arxiv.org/abs/2610.09111) considered low-margin recomputation. Here the reference is exhaustive per-question matching of a fixed score table, and we separately count disagreement with the measured one-row decision. The comparison concerns these two exports, their recorded orientation and the fixed ten-choice scoring path.

前人已研究混批与低边距重算。本表分别衡量配对空间中遗漏的严格落败和偏离实测单条决策的次数。结论限于本次导出、固定行序与十选项计分路径。

## 主轮数据 · Measurements

Qwen2.5-0.5B-Instruct，Windows CPU。每种导出独立运行同一批 1,000 道 MMLU-Pro 十选题。每题一次预填充、45 次成对解码、一次重复核验和 10 次单条解码。合计 114,000 次调用。校准题与后续重开进程的重复观测均未计入。

A losing matching strictly beats the adjacent leader. Each item contributes once to each row. Intervals are two-sided 95% Clopper–Pearson intervals for the fraction of all 1,000 items. Similar wording and deterministic filtering limit generalization.

| 配置 | 可严格落败 | 95% 区间 | 九轮漏检 | 95% 区间 | 初始 / 最差 / 单条并列 | 640 种轮转漏检范围 |
|---|---:|---:|---:|---:|---:|---:|
| INT8 | 503 | 47.15–53.44% | 104 | 8.58–12.46% | 0 / 0 / 0 | 80–123 |
| FP32 | 0 | 0.00–0.37% | 0 | 0.00–0.37% | 0 / 0 / 0 | 0–0 |

## 选择性回退 · Fallback decisions

初始策略取相邻配对的首选。回退时采用同题实测单条首选。暴露指放行了可能严格落败的初始首选。偏离指最终决策不同于单条首选。两者均不能等同于答错。增、减均以相邻配对为基准。

| 配置 | 策略 | 回退 | 暴露 | 偏离单条 | 答对 | 错转对 | 对转错 |
|---|---|---:|---:|---:|---:|---:|---:|
| INT8 | 不回退 | 0 | 503 | 156 | 131 | 0 | 0 |
| INT8 | 独立极值 | 517 | 0 | 2 | 135 | 18 | 14 |
| INT8 | 精确边距 | 503 | 0 | 2 | 135 | 18 | 14 |
| INT8 | 校准阈值 | 835 | 4 | 0 | 135 | 18 | 14 |
| INT8 | 全部回退 | 1000 | 0 | 0 | 135 | 18 | 14 |
| FP32 | 不回退 | 0 | 0 | 0 | 159 | 0 | 0 |
| FP32 | 独立极值 | 0 | 0 | 0 | 159 | 0 | 0 |
| FP32 | 精确边距 | 0 | 0 | 0 | 159 | 0 | 0 |
| FP32 | 全部回退 | 1000 | 0 | 0 | 159 | 0 | 0 |

FP32 校准阶段没有严格落败样本，按方案省略拟合阈值。两种配置均复用已经采集的完整分数表。回退次数不能折算成服务时延或实际节省的算力。

## Five planned contrasts · 五项配对检验

Counts b and c are the numbers of A-only and B-only events. Differences and both standard errors are in percentage points. All p values are exact two-sided McNemar results before rounding. Holm adjustment uses all five comparisons together.

| A − B | b | c | Δ (pp) | SE₀ | SE | p | Holm p |
|---|---:|---:|---:|---:|---:|---:|---:|
| INT8 − FP32 · 严格落败 | 503 | 0 | 50.3 | 2.243 | 1.582 | 7.6373e-152 | 3.8187e-151 |
| INT8 − FP32 · 漏检 | 104 | 0 | 10.4 | 1.020 | 0.966 | 9.8608e-32 | 2.9582e-31 |
| INT8 极值 − 精确 · 回退 | 14 | 0 | 1.4 | 0.374 | 0.372 | 0.00012207 | 0.00024414 |
| INT8 阈值 − 精确 · 回退 | 336 | 4 | 33.2 | 1.844 | 1.517 | 4.9433e-94 | 1.9773e-93 |
| INT8 阈值 − 精确 · 偏离单条 | 0 | 2 | -0.2 | 0.141 | 0.141 | 0.5 | 0.5 |

标准误分别按零假设和样本分布计算。首选、回退策略和五个检验均在主轮前确定。独立程序用整数穷举分差，二项递推及 31 个交集的闭合检验核对显著性结果。此表仅报告主轮，尚需对两轮独立重开进程的结果分别核验。
