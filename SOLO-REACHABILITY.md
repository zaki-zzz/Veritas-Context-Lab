# When all 945 pairings agree and the one-row call differs
# 全部 945 套配对一致，为什么仍和单条推理不同？

**Item 468.** The measured one-row choice was C. Every pairing chose B. Even the best pairing for C left it 0.114071 nats behind B. Item 722 reverses the letters. Discovering a pairing that defeats the initial leader and recovering the one-row choice are different tasks.

**第 468 题**单条推理选 C，所有配对都选 B。即使给 C 选最有利的配对，它仍落后 0.114071 纳特。第 722 题恰好反过来。只要批大小固定为 2 且行序不变，这两题都无法靠重排搭档恢复单条首选。

```sh
python -B -m veritas.solo_reachability --item 468
python -B -m veritas.solo_reachability --item 722
python -B -m veritas.solo_reachability --model qwen
python -B -m veritas.solo_reachability --model fp
```

Use Python 3.10+ and the standard library. The item index is one-based in the [frozen primary evaluation](PRIMARY.md). The returned target, rival and pairing vertices use zero-based option indices. The gap is an exact rational sum and difference of stored binary64 terms. The named letters show how often each option wins.

题号从 1 开始，选项编号从 0 开始。单题命令返回每个选项胜出的配对数量、最有利的完整配对及精确分差。使用标准库即可，无需模型或答案。

## What a search can recover · 哪些题能靠重排恢复

| Number of pairings selecting the one-row winner / 选中单条首选的配对数 | INT8 | FP32 |
|---|---:|---:|
| All 945 / 全部 | 495 | 1,000 |
| 1–944 / 部分 | 500 | 0 |
| 0 / 从未 | 5 | 0 |

The initial adjacent pairing differed from one-row inference on 156 INT8 questions. An alternative pairing could recover the one-row choice on 151. Adding the nine fixed rounds recovered 140 of these 151 and missed the other 11. The remaining five questions are impossible to recover by any of the 945 measured-score matchings.

INT8 有 156 道题的相邻配对和单条推理不一致。其中 151 道存在能选中单条首选的配对。加测固定九轮可以找回 140 道，仍有 11 道需要其他配对。剩下 5 道即使检查全部配对也找不回。

| Item / 题号 | One-row / 单条 | Winners over 945 matchings / 胜出次数 | Best target lead in nats / 目标最优分差 |
|---:|:---:|---|---:|
| 287 | J | B × 675, E × 270 | −0.052415 |
| 468 | C | B × 945 | −0.114071 |
| 628 | G | A × 915, F × 30 | −0.007812 |
| 722 | B | C × 945 | −0.007514 |
| 800 | A | B × 195, C × 750 | −0.159612 |

Three of the five show multiple pair winners. The exact guard in the primary experiment routed those three to one-row inference. The other two explain the two disagreements that survived its fallback policy. Ground-truth correctness requires a separate answer-key comparison.

五道题中三道的配对首选可变，主轮的精确边距策略把它们送回了单条推理。另两道的配对首选从未变化，正好解释了该策略仍偏离单条推理的两道题。这里没有用标准答案，无法据此判定哪个选项正确。

## Why the optimum is exact · 最优值如何得到

Fix the one-row target and one of its possible partners. This fixes the target's score and one rival's score. For every other edge, use its stronger endpoint as its cost. Compare endpoints by (score, negative option index). Minimizing the strongest remaining rival is a bottleneck perfect matching problem.

For a remaining vertex set S, fix its smallest element i. Every matching uses exactly one mate j for i. For each possible j take the larger of the edge cost and the best bottleneck on S without i and j. Minimize this maximum over j. An empty remainder contributes no opponent. Induction on the remaining size proves the recurrence. Include the fixed partner when taking the final maximum. Recover the matching from the stored minimizing choices.

Among possible partners maximize (target lead, index of the strongest rival). This second coordinate handles a zero lead. Some matching selects the target exactly when the best lead is positive or it is zero and the target has a smaller index than the rival. This subset implementation uses O(K 2^K) comparisons and O(2^K) states, with K capped at 16. The separate [worst-margin check](veritas/matching_guard.py) takes O(K²) score operations.

固定目标及其搭档后，两者分数确定。其余每条边的代价取较强端点的分数，同分优先编号小者。剩余集合中固定最小编号，依次尝试所有搭档，在每种情况下取该边代价与剩余集合最优瓶颈的较大值，再对所有搭档取最小值。每种匹配都恰好落入其中一种选择，所以按集合大小归纳即可证明递推式。对目标的每个搭档重复，选最有利的完整配对。分差相同则取最强对手编号较大者，从而正确判定同分时目标能否胜出。此处的子集算法仅处理至多 16 个选项。

## Evidence and scope · 证据与范围

An independent integer oracle enumerates all 945 matchings on each of 2,000 question/export tables. It checks the optimum, the rival, the reachability decision and a reconstructed witness. The count of wins by option is available separately through [choice coverage](CHOICE-COVERAGE.md).

This is a post hoc diagnostic, separate from the five frozen primary contrasts. It uses the measured one-row choice and every pair score. It does not estimate the cost of live scheduling or generalize to other row orders, prompts or devices. No additional model calls were made.

独立整数穷举覆盖 1,890,000 套配对。复核最优值、对手、能否胜出以及见证。这是主轮后的探索性分析，原五项检验保持不变。需要原始单条和成对得分，不能据此声称实际加速。本次没有新增推理调用。

## Related work · 查重 2026-12-27

[Gabow and Tarjan](https://collaborate.princeton.edu/en/publications/algorithms-for-two-bottleneck-optimization-problems/) studied bottleneck matching. [Kasa et al.](https://arxiv.org/abs/2610.09111) evaluated serving-context variation and canonical fallback. [Abbas et al.](https://arxiv.org/abs/2611.32848) studied batch effects in quantized models. The present audit applies a classical matching objective to the *best* attainable lead of a measured one-row target. The finite score tables allow checking both positive witnesses and cases with no favorable matching.

瓶颈匹配本身已有成熟研究。此处将它用于确定单条首选能达到的最好分差，再用完整分数表逐项核对。
