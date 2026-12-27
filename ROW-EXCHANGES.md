# B keeps its partner and loses · B 的搭档没变，首选变了

```sh
python -B -m veritas.row_exchanges --item 100
```

**Read the `adjacent_fixed` witness.** On evaluation item 100, B wins the
adjacent schedule and all nine rounds of the fixed rotation. It keeps A as
its partner in both schedules below. Change only the partners of C and D.
C overtakes B. Every option stays in its own batch row.

**看输出中的 `adjacent_fixed`。** 第 100 题的相邻配对和固定九轮都选 B。
下面两套配对中，B 一直与 A 同批，分数没动。交换 C 和 D 的搭档后，C 反超。
十个选项的批内行位全部保持不变。

| Fixed pairs / 不动的三对 | Exchanged pairs / 另外两对 | B | C | B lead / 领先值 | Winner / 首选 |
|---|---|---:|---:|---:|:---:|
| AB FH IJ | CE DG | −3.673186 | −3.799990 | +0.126804 | B |
| AB FH IJ | CG DE | −3.673186 | −3.656210 | −0.016976 | C |

Scores in nats, rounded for display. Item numbers start at 1. In JSON A is 0,
B is 1, and so on. Each witness includes all five pairs, exact scores and the
lead of the adjacent winner over its strongest rival. The winning schedule in
a witness need not be the original adjacent schedule.

表中分数按自然对数计算，仅展示值做了舍入。题号从 1 开始，选项 A 对应 0、
B 对应 1。每组见证提供五对搭档、精确得分和相邻首选对最强对手的领先值。
见证中的获胜调度可以与原相邻配对不同。

## How often does this happen? · 有多少题能这样反转？

The adjacent winner could strictly lose on 503 of 1,000 INT8 questions.
The nine fixed rounds missed 104 of those questions. Each row below counts
questions admitting at least one qualifying comparison. Rows overlap.

1,000 题中，INT8 的相邻首选有 503 题能严格落败，固定九轮漏了其中 104 题。
每行只要存在一组符合条件的见证就计一次，同一道题可计入多行。

| Condition / 条件 | All / 全部 1,000 题 | Among misses / 漏检 104 题 |
|---|---:|---:|
| Only A–E in row zero / 只看 A–E 在首行的组 | 412 | 63 |
| Any one of 42 groups / 允许任一行位分组 | 501 | 104 |
| One exchange of two pairs / 只交换两对 | 501 | 104 |
| Leader keeps a partner / 首选搭档不变 | 485 | 96 |
| Leader keeps its original adjacent partner / 首选保留最初的相邻搭档 | 198 | 9 |
| Overtaker keeps a partner / 反超者搭档不变 | 488 | 102 |
| Both kinds, separate exchanges / 两种见证分别存在 | 478 | 95 |

The last four rows each require a single exchange per witness. The last row
needs **two different witnesses**. If both the original leader and its
overtaker kept their partners in the same exchange, both scores would be
fixed and their order could not reverse. Only the leader can stay fixed on
seven questions, only the overtaker on ten, and neither on six. A fixed
exchange applied across all questions finds 8–148 reversals, depending on
which exchange is chosen. FP32 yielded zero strict losses on these questions.

后四行的每份见证只交换两对。最后一行需要**两份不同的见证**。若在同一次
交换中双方都保留搭档，两者分数都不变，严格胜负就无法反转。501 题中还有
7 题仅能固定首选，10 题仅能固定反超者，6 题两者都不能固定。若在所有题上
预先指定同一交换，3,150 个选择各能检出 8 至 148 题。FP32 未见严格落败。

## Why compare rows? · 为什么要控制行位？

Each archived call puts the lower label first. Group all 945 perfect matchings
by the five labels in row zero. We compare a strict win and a strict loss for
the same adjacent leader within one group. The 42 groups contain 24,788
unordered schedule pairs and 3,150 legal single exchanges. An exchange keeps
three pairs and reconnects the other two without moving a label between rows.

Within a group the exchanges connect all schedules. Process the row-zero
labels from largest to smallest. Give each its desired partner by exchanging
with the smaller label that currently holds it. The latter can take the
displaced partner because its index is smaller. This leaves the processed
labels untouched. Along this path a strict win must become a strict loss in
one step if there are no ties for first. Both archives are tie-free at the
top. The tests include a tied table where the one-step implication fails.

每对都让小编号在首行。按首行五个编号将 945 套调度分为 42 组，组内有
24,788 对调度，其中 3,150 对只需一次合法交换。固定首行集合，从大到小
依次给首行选项换回目标搭档。当前占用目标搭档的未处理选项编号更小，
可以接手被换出的搭档。这样可以连通组内任意两套调度，且不影响处理过的
选项。若全程没有首位并列，从严格赢到严格输必定有一步发生反转。两份
主轮归档没有首位并列，测试另含一个因并列而无法单步反转的反例。

**Exceptions.** On items 68 and 331, A wins all 105 matchings containing AB
and B wins the other 840. B occupies row one only with A. These tables leave
the row and partner explanations entangled.

**例外。** 第 68 和 331 题中，含 AB 的 105 套调度都选 A，其余 840 套都选 B。
B 只有与 A 同批时才在第二行。这两题无法拆开行位与搭档的影响。

## Scope and replay · 范围与复算

```sh
python -B -m veritas.row_exchanges
python -B -m veritas.row_exchanges --model fp
python -B -m unittest test_row_exchanges
python reproduce.py
```

Python 3.10+, standard library. The first two commands print item lists.
The full replay checks counts and a digest of every item and selected witness.
[Study protocol](PRIMARY.md) · [Input digests and expected results](evidence/claim.json).

Python 3.10 及以上，使用标准库。前两条输出逐题清单。完整复算核验计数和
包含逐题见证的摘要。[主轮方案](PRIMARY.md) · [输入摘要与预期结果](evidence/claim.json)。

Reviewed 2026-12-27. [LLM-42, Figure 7](https://arxiv.org/html/2601.17768v2)
distinguishes the position of an input within a batch.
[Abbas et al.](https://arxiv.org/html/2611.32848v1) study changes across
batch compositions. Here we reuse the same 45 measured edges for all groups.
Expanding from one group to 42 admits more comparisons at fixed input cost.
This post hoc count uses Qwen2.5-0.5B-Instruct on one Windows CPU and scores
the letter plus a newline. It cannot identify a causal operator, estimate
traffic frequency, or establish accuracy or latency improvements.

2026 年 12 月 27 日对照上述原文。[LLM-42](https://arxiv.org/html/2601.17768v2)
区分批内位置，[Abbas 等](https://arxiv.org/html/2611.32848v1)评估批次组成。
此处所有分组复用同一批 45 次配对测量。扩至 42 组增加了调度比较量。
这项事后分析仅涉及一台 Windows CPU 上一个模型的标签加换行计分。
无法据此归因某个算子、估计线上频率或推断准确率与延迟收益。
