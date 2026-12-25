# Same code, two spellings · 同一个答案，两种格式

**Question.** When we supply the correct code so far, does a leading space change how often full and split prefill disagree about the next token? Prior free runs, swap results and tokenizations are known. The following analysis choices precede new forced inference. This is a follow-up on existing prompts.

**问题。** 给定正确答案的前缀，开头一个空格会改变整段和分段输入对下一个 token 的分歧率吗？已经看过自然输出、替换实验及分词。本方案在新的强制推理前写下，沿用已有提示。

1. Use all 120 matched texts in the [replay](README.md). Rebuild inputs and check the model digests, tokenizer and CPU setup. For each export, prefill the whole prompt or all but its last token followed by that last token. Start a fresh cache for each path. Alternate schedule order by row and spelling order by row pair. No early exit based on the model's own preference.
2. Force the standalone encoding of the expected 12 ASCII characters plus LF, with or without one leading ASCII space. Record the greedy ID **before** each substitution. Require an exact decode, stable prefix lengths and first-token agreement with earlier natural runs. There are 960 paths. These are conditional predictions, with access to the answer.
3. Match the number of code characters already supplied, ignoring the optional space. Use only interior positions 1–11 that are token boundaries for all four encodings of that prompt. Require at least one shared interior position on every prompt. Compare full versus split IDs **within** an export and spelling. Never compare numeric IDs across vocabularies. A proposed stop counts like any other ID.
4. Primary statistic per export is the mean across 120 prompts of each prompt’s fraction of shared positions with different greedy choices. Report the paired change (space minus bare) and its range when omitting each of 20 seeds in turn. Also count switches into and out of disagreement, pooled position counts and overlap of disagreement locations between exports for each spelling. Count by prompt, with both positions and all widths of each seed kept together. The omission range is a sensitivity check.
5. Spacing can change token boundaries, position numbers and the cache. No attribution to a specific operator. We do not score forced answers as successful retrievals. Results are descriptive for these pinned exports and synthetic texts.

## 中文方案

1. 复用 120 条文本和两个固定导出。整段与末 token 单独输入各用新缓存，逐行交替先后顺序，每两行切换格式顺序。即使模型自己想停，仍继续提供正确前缀。
2. 将 12 个 ASCII 字符和换行符单独分词，分别加或不加一个前导空格。每次替换前保存贪心首选 ID，核对逐段解码和自然首步。共 960 条条件预测轨迹。
3. 忽略开头的空格，按已给的代码字符数对齐。只取 1 至 11 中四种分词都有的边界。每条提示必须至少有一个共同边界。仅在同一导出、同一格式内比较两个输入方案。预测停止也参与比较。
4. 每条提示先求共同位置上的分歧比例，再按提示等权平均。比较加空格减去无空格的配对差值。逐个剔除种子，连同其两个位置、三个宽度一起移除，报告差值范围。另统计分歧的增减、合并位置数和跨导出的分歧交集。
5. 空格可能改变分词、位置和缓存。这里只测给定前缀后的偏好，不能据此判断自由回答的准确率或确定某个算子的作用。

Related work / 相关工作 · [Cache reuse and quantization](https://arxiv.org/abs/2609.04748) · [Numerical nondeterminism](https://arxiv.org/abs/2506.09501) · [Cross-configuration attention alignment](https://github.com/RL-Align/RL-Kernel/issues/235)
