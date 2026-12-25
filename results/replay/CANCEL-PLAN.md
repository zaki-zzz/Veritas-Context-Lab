# Can identical terms be dropped? · 相同的得分项能约掉吗？

Written before the new inference runs. We have seen the earlier boundary, scale and segmentation experiments. This is a new measurement on the same 68 synthetic prompts as [the matched-length study](MATCHED-PLAN.md), with 34 codes and two insertion positions. No new independent test set.

1. Use the two pinned quantized CPU exports, batch one, five intra-op threads. Use spelling L. Vary only the last digit from 0 through 9. Each completion has 11 shared token IDs, one digit and a line feed. Process prompt plus first 12 completion IDs in one call from empty cache. The line feed is a target only. Assert identical input through the penultimate ID and verify decoded text.
2. Compute natural-log probabilities in float64 from the float32 logits. For candidate d let C be the sum for the 11 shared targets, D the last digit log probability, and E the line feed log probability. Compare J = C + D + E with S = D + E on the very same logits. In exact causal scoring C would cancel. **Primary per export** count prompts with at least one strict pair reversal between J and S over all 45 pairs. Report strict reversals, ties, changes to the maximizing set, the correct digit's rank, and how often it wins outright. A tie is not a strict reversal. Compare without rounding and also require both absolute pair margins above 0.000001 in a sensitivity check. Report both placements and how many of the 34 codes are affected. Do not count pairs as independent observations.
3. For each prompt also run the same original model through the 11 shared tokens only. Score all final digits on this one vector. Add each candidate's E from its full pass to obtain reference R. Compare S vs R and J vs R separately. This uses prefix recomputation, not sequential KV decoding. All ten candidate IDs differ at the same place. Keep E because the last digit can affect the line feed. Use the shared vector's ordering alone only for the digit-only diagnostic.
4. Repeat all ten full passes with the existing 96/128-site graph edits that estimate dynamic ranges from all positions except the last input ID. Within each prompt verify the complete logit rows used for C and D are invariant across candidates by digest. Report any exceptions and repeat J vs S. The last row for E may change under this intervention. For the first and last codes at both placements, compare the full-window edited graphs against the originals over all 13 scored rows and run the original Qwen FP32 export on these same four prompts. No speed comparisons. Treat unexpected results as findings to investigate.
5. Store log probabilities, digests, candidate IDs and environment. Report every row and retain null outcomes. This is a diagnostic on artificial continuations, not a claim about all runtimes or published leaderboards.

## 中文

沿用已公开的 68 条提示、两种插入位置和 L 编码。每条只改末位，遍历 0 到 9，换行只用作预测目标。一次前向中，对 11 个相同目标的自然对数概率求和，记作 C。再加末位 D 和换行 E 得 J。只保留 D 和 E 得 S。若先前得分严格不受后文影响，C 应能约去。

主指标为每个量化导出中至少一对候选发生严格换序的提示数。每条有 45 对。平局单列，同时报告两边分差都超过百万分之一的结果。再用一次共同前缀推理得到所有末位的分数，保留原来各自的换行项作为 R，与 J 和 S 分别比较。分开记录首选集合、正确末位排名、插入位置和受影响的编码数。

两款量化导出都把统计范围缩到最后一个输入之前再测一轮。检查相同目标和末位预测的整行分数是否逐字节相同。首尾两个编码的两个位置另测改图全窗口与原图的一致性，并对照 Qwen 全精度导出。先前实验结果已知，本轮未独立抽取新样本。
