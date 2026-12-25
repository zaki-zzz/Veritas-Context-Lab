# How early do two answers diverge? · 两路答案何时分叉？

[One forced decision · 只换一个 ID](../replay/SPACE.md) · [Protocol and method / 双向干预方法](../replay/README.md)

[128 quantizers, 720 forward passes / 128 处量化干预](WINDOW.md) · [Linux repeat / Linux 复跑](LINUX.md) · [Explore 120 timelines](https://zaki-zzz.github.io/Veritas-Context-Lab/results/family/) · [交互查看 120 组时间线](https://zaki-zzz.github.io/Veritas-Context-Lab/results/family/?zh)

[Plan before inference / 实验前方案](https://github.com/zaki-zzz/Veritas-Context-Lab/blob/467e82d06a482745173d1f65b833b9299a7b6db7/results/family/PLAN.md) · [Pairs / 逐对数据](pairs.json) · [Counts / 汇总](summary.json) · [Interactive Qwen comparison / Qwen 交互图](https://zaki-zzz.github.io/Veritas-Context-Lab/results/holdout/)

## English

One pass through the prompt or a split before its final token? The choice changed exact-match correctness on **24 of 120** texts for SmolLM2 and **18 of the same 120** for Qwen. Only **five texts** flipped on both. The other 83 flipped on neither. Both schedules got 34 right together on SmolLM2, only full got 13, only split got 11 and both missed 62.

We fixed a 14-token comparison before running SmolLM2. An alert means at least one generated ID differs within the window. Compare within a model. All windows count the stopping token when present.

|SmolLM2 window|Alerts|Flips caught|Missed|Equal-score alerts|
|---:|---:|---:|---:|---:|
|1|47|22|2|25|
|8|57|24|0|33|
|12|58|24|0|34|
|14|58|24|0|34|
|32|58|24|0|34|

**How much warning?** We checked stopping times after designing the experiment. Let t be the first differing generated ID (one-based). With identical deterministic stops, identical IDs through the shorter output would end both answers together with the same score. A flip therefore requires t ≤ min(L_full, L_split). Every correct output here ended by step 14. This alone explains complete coverage at 14. The table separates divergence before the correct answer ends from divergence while both outputs still have tokens left.

|120 pairs per group / 每组 120 对|Flips / 翻转|Latest t / 最晚分歧|Before correct stop / 早于正确侧结束|Before both stops / 早于任一侧结束|
|---|---:|---:|---:|---:|
|Qwen original / 原组|13|14|8|8|
|Qwen fresh / 新组|18|14|12|11|
|SmolLM2 matched / 同文组|24|2|24|12|

In 11 SmolLM2 flips the wrong response already contained a newline on its first ID. One more ended on the first ID with EOS. A step-one difference can coincide with the end of an answer. These are offline counts with access to both outputs. They do not measure a runtime saving.

A synthetic counterexample shows why 14 cannot be inferred from the target width. Emit ABCDEF012345 and two spaces as 14 single-character IDs on both sides. Then emit a newline on one side and a period followed by a newline on the other. Only the first line passes after trimming. Both tokenizers can decode these ID sequences. This is a constructed test case.

**Reproduction.** Use the three files named in [setup](setup.json) for [SmolLM2](https://huggingface.co/HuggingFaceTB/SmolLM2-360M-Instruct/tree/a10cc1512eabd3dde888204e902eca88bddb4951) and [the earlier Qwen files](../holdout/setup.json). Place model_quantized.onnx at each directory root. The collector verifies SHA-256. It reconstructs 246-ID Qwen inputs and checks ASCII round trips through SmolLM2 (258–264 input IDs, 8–12 IDs per standalone target). Model, tokenizer and export all change together. The CPU run used ONNX Runtime 1.32.0, NumPy 2.5.5, tokenizers 1.0.1, five intra-op threads and one inter-op thread. The first two commands below check exported metadata offline. The last two run inference and audit raw IDs in new directories. Public summaries alone cannot authenticate the model run.

~~~sh
python -m veritas.family_audit
python -m veritas.seed_resample
python -m veritas.family --qwen QWEN --model SMOL --out RAW
python -m veritas.family_audit --qwen QWEN --model SMOL --raw RAW --out EXPORT
~~~

On Qwen, split minus full exact matches changed from +7 to −6. For a descriptive sensitivity check we resampled 20 whole seeds with replacement separately in each group, keeping six prompts together. In 20,000 draws (Python Random seed 36120), sorted zero-based positions 499 and 19499 of the difference were −23 and −3. This describes these seed groups and template.

## 中文

同一条提示一次送完，或把最后一个 token 单独送入，结果会怎样？120 条相同原文中，SmolLM2 有 24 条正误翻转，Qwen 有 18 条。两者交集仅 5 条，另有 83 条两边都没翻转。SmolLM2 两种方式都答对 34 条，仅整段答对 13 条，仅分段答对 11 条，都答错 62 条。

实验前锁定 14 步。比较同一模型两次生成的 ID，窗口内有差异就报警。第一张表依次列出窗口长度、报警数、发现的翻转、漏掉的翻转和同分警报。14 步抓住了全部 24 次翻转，也报出了 34 对同分答案。

**能提前多久发现？** 这是事后分析。两路共用确定的停止规则。只要较短答案结束时 ID 还完全相同，两边就会同时停止、得到相同分数。因此要发生正误翻转，首次分歧最迟要在较短答案结束时出现。三组正确答案都在 14 步内结束，足以解释全覆盖。SmolLM2 有 11 次翻转是错误侧第一个 ID 就含换行，另有 1 次在第一步直接输出结束标记。要求两边都还有后续输出时，能提前看到分歧的只剩 12 次。实际节省多少时间需要另测。

目标码有 12 个字符，正确答案仍可能超过 14 步。构造两路逐字符输出相同的 ABCDEF012345 和两个空格，随后一路换行，另一路输出句点再换行。去掉首尾空白后只有前者正确，第 15 步才分歧。这是用两套分词器验证过的人工测试样例。

按上面的链接准备两套模型文件，核对 SHA-256。前两条命令离线复算，后两条用新目录重新推理并检查原始输出。每条 Qwen 输入为 246 个 ID，转为 SmolLM2 输入后为 258 至 264 个，逐字节核对原文。两套模型的结构、大小、分词器和导出文件同时变化。公开摘要可核对统计，独立核验评分需要原始输出。

Qwen 分段比整段答对的数量由多 7 条变为少 6 条。每组各自有放回抽取 20 个种子，每个种子的六条提示一起保留。用随机种子 36120 重采样两万次，新旧差值排序后从零计数的第 499 和 19499 项为 −23 和 −3。这个范围描述当前种子和模板下的波动。

## Related measurements · 相近研究

[Swazinna et al., Fig. 3](https://arxiv.org/pdf/2612.39664#page=5) compare character divergence relative to the longer response. [Cross-precision decoding](https://arxiv.org/pdf/2609.26621#page=4) studies first token divergence under a precision change. Here we keep the export fixed within each pair and count how often divergence precedes both stops. 前者按较长回答归一化字符分歧位置，后者比较不同精度下的首次 token 分歧。本实验每对固定同一导出文件，统计首次分歧是否早于两侧停止。

AI assisted with design, code, execution, analysis and writing. 设计、代码、运行、分析和写作使用了 AI 辅助。
