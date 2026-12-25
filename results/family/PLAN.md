# Does the comparison window transfer to a second model family?

[Earlier fixed-window study](../holdout/README.md) · [Model and revision](https://huggingface.co/HuggingFaceTB/SmolLM2-360M-Instruct/tree/a10cc1512eabd3dde888204e902eca88bddb4951)

Before inference, freeze the same cutoff of 14 generated IDs and reuse every one of the 120 holdout texts in its original order. Decode the original 246 Qwen input IDs, encode the resulting ASCII text with SmolLM2 without added special tokens, and require byte-for-byte round trips. Keep the task in plain completion format. Each of 60 target codes appears at two positions. Target token widths can change.

For the pinned SmolLM2-360M-Instruct model_quantized.onnx on the CPU, alternate the order of one full prefill and a split immediately before the final token. Use batch size one, five intra-op threads, one inter-op thread, greedy decoding, an empty initial cache for each run, and at most 32 generated IDs. Stop on EOS (ID 2), newline or the cap. Compare the stripped first line to the target case-sensitively. Use the same flip and alert definitions as the earlier protocol.

Report missed flips at 14 out of all flips and additional alerts with equal scores. If no flips occur report the counts and leave the detection rate undefined. Report full-only and split-only hits, both-correct and neither-correct counts, the 1/8/12/32 checkpoints, and how many inputs flip on both exports. A run is comparable on prompt text. Tokenizers, model sizes, architectures and exports differ. This tests the fixed rule across two systems without identifying which difference causes a change.

## 中文方案

在推理前锁定 14 步。按上轮顺序复用 120 条原文和 60 个目标码。先解码 Qwen 的 246 个输入 ID，再用 SmolLM2 重新编码，不添加特殊 token。逐字节核对原文，沿用纯文本补全格式。两套分词器可产生不同的输入长度和目标编码长度。

每条提示比较整段输入与最后一个 token 单独输入。两种方式轮换先后顺序，每次清空缓存。CPU 单条推理，算子内五线程、算子间单线程，贪心生成上限 32 个 ID，遇到换行、EOS 或上限即停。首行去除首尾空白后区分大小写精确匹配。

统计 14 步漏报数、正误变化总数和同分警报。没有变化时检出率留空。同时报告两种输入方式的正误组合、1、8、12、32 步的结果，以及两套模型均出现正误变化的提示数。模型大小、结构、导出版本和分词器同时变化，单项归因需另做对照。

AI-assisted protocol / AI 辅助设计。
