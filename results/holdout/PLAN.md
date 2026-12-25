# Does a 14-token check transfer to new seeds? / 14 步能覆盖新种子吗？

The [previous comparison](../boundary/README.md) captured all 13 observed exact-match flips at step 14. That cutoff was chosen from the same observations. Freeze it here before the next inference run.

* Use seeds 2001–2020, positions 0 and 50 and widths 8, 10 and 12. Check that 120 input arrays and 60 target codes are disjoint from the earlier width study before inference. Each code occurs at both positions.
* Reuse the same CPU model, greedy decoding, full 246 and split 245 + 1 schedules, first-line exact match and 32-token cap. Shuffle prompts with seed 251214 and alternate which schedule runs first.
* Primary endpoint is the number of exact-match flips missed by a 14-token comparison, out of all flips. A flip has exactly one correct answer. The first different token ID or termination followed by a longer sequence alerts at its one-based position. Report no rate if there are no flips. One missed flip refutes full coverage on this grid.
* Report alerts on pairs with unchanged scores, score transitions, and descriptive counts for windows 1, 8, 12 and 32. Include all 120 pairs, including non-flips and equal outputs. No cutoff tuning. Each seed contributes six related observations from one prompt family.

上一轮用全部数据选出的 14 步能捕捉 13 次正误变化。此次在新一轮推理前锁定 14 步。使用 2001–2020 共 20 个新种子、两个位置和三种编码长度，先核对 120 条输入和 60 个目标码与旧组无重叠。每个目标出现两次。

沿用原 CPU 模型，保持 32 步上限和首行精确匹配，比较完整输入与 245 + 1。按种子 251214 打乱，轮换先后。主要结果为 14 步漏掉的正误变化数及总变化数。若无翻转则不报比例。首个不同 ID 或较短序列结束后另一条仍继续的第一步触发警报。漏掉一次就排除本组全覆盖。

同时报告正误未变的警报、正误转移及 1、8、12、32 步的描述性结果。保留全部样本。每个种子对应六条相关观测，仍使用同一类提示。

[Runner / 实验代码](../../veritas/holdout.py) · AI-assisted design and software / AI 辅助设计与实现。
