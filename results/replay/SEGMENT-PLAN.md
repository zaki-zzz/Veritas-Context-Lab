# Does the same visible prefix change the prefill comparison?
# 同一段可见前缀换一种编码，会改变整段与分段的比较吗？

This is a prospective extension of [the two-spelling experiment](format/README.md). We already know its outcomes. In those prompts all 46 letter starts changed encoding, and all 74 digit starts kept an isolated space. We will hold the visible prefix fixed in a third arm.

前一轮的结果已经可见。46 条字母开头样本加空格后都改变了编码，74 条数字开头样本都保留单独的空格。现在增加第三种编码，同一提示内比较相同可见文字。

## Before new inference · 推理前方案

1. Keep the two pinned CPU exports, the existing 246-token Qwen input builder, positions 0 and 50, widths 8, 10 and 12, and the same text on SmolLM2. Use the 120 earlier prompts (seeds 2001–2020) as a development set. Repeat on 120 new prompts from seeds 3001–3020. Check all new texts and answers against both earlier width cohorts. No answer selection by outputs.
2. A is the bare code plus LF. B encodes one leading ASCII space, the code and LF together. C concatenates the single space token with the IDs of A. Require identical decoded B and C, including all shared prefixes. When B and C have identical IDs, reuse B and count zero extra runs. Retain such rows for the overall A to B comparison only. Publish any exceptions to the previous first-character rule.
3. At each arm compare full prefill with a separate last prompt token. Force the reference answer, recording the greedy choice at every step. Use positions after 1–11 code characters shared by all arms of both exports. Stop and investigate if any prompt has no eligible position or the next target IDs differ within a model at these positions.
4. Primary contrast per export on the new set is B minus C on prompts where B and C differ in both exports. Take the mean disagreement indicator within a prompt, then average paired differences equally across prompts. Also report B minus A on all prompts as a replication and C minus A on the primary subset as a decomposition. For each contrast report the full estimate and the range after leaving out each seed with all its prompts. Report both cohorts separately, including null or reversed results. No direction or significance threshold.
5. Reuse published A and B traces for development. For new inference start each distinct path with empty cache, or reuse an identical prefill within a prompt and schedule. Report actual independent paths and shared work separately. The estimand is sensitivity to representation under teacher forcing. Token count, cache contents and positions may change. Free-answer accuracy is a different outcome.

1. 两个固定 CPU 导出沿用原输入生成器。每个种子有两个位置、三个宽度。旧样本 2001–2020 用来开发，新增 3001–3020 独立报告。核对新文本和答案与两批旧样本无重叠。
2. A 为答案加换行，B 在其前加一个空格后整体分词，C 先单独编码空格再接 A 的 token。B 与 C 解码文字必须相同。ID 完全相同时只运行一次，保留在全体 B 减 A 比较中，另报告首字符规律是否出现例外。
3. 整段读入与单独读入末 token 两种方案都按给定答案逐步记录贪心选择。只保留两个模型三种编码在 1 到 11 个字符后共有的边界，核对同一模型的下一目标 ID。
4. 新样本的主比较为两个模型中 B 与 C 都不同的提示上，分歧率 B 减 C。先在提示内平均，再对提示等权。另报告全体的 B 减 A 和同一子集的 C 减 A，逐个去掉完整种子。两批分开，不设方向与显著性门槛。
5. 旧样本复用已发布的 A、B。新轨迹从空缓存开始，允许同提示同读入方式共享完全相同的预填充，分别说明复用与实际运行次数。同文换码仍会影响长度、缓存及位置，不能解释为自由作答准确率。

Earlier work / 相关工作 · [Non-canonical tokenizations](https://arxiv.org/abs/2506.19004) · [Tokenization space](https://aclanthology.org/2024.emnlp-main.230/) · [Numerical nondeterminism](https://arxiv.org/abs/2506.09501). Here the outcome is a paired change in prefill disagreement at matched character boundaries. 本实验在相同字符位置比较两种读入方式的分歧率变化。
