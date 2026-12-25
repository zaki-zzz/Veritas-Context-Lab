# Can one forced choice restore the rest of an answer?
# 只换一步，后面能自行恢复吗？

[Worked example · 两次都答错，换入一个空格后答对](SPACE.md) · [Raw trajectories · 逐步数据](space.json)

[Protocol fixed before intervention / 干预前方案](https://github.com/zaki-zzz/Veritas-Context-Lab/blob/625938c3657135454203192e985b169449f669cd/results/replay/PLAN.md) · [Matched inputs / 同文对照](../family/README.md) · [Collector / 采集](../../veritas/replay.py) · [Audit / 复算](../../veritas/replay_audit.py)

## What counts as recovery? · 怎样算恢复？

Let F read the entire prompt at once and S read its final token separately. To test S against F, start S with an empty cache. At the first different choice emit F's ID in place of S's own choice. Feed this ID to the next S step, retaining S's own cache. Stop immediately if the replacement ends the response. Reverse the roles for the other direction. The question is whether every subsequent greedy ID matches, including the stop. A correct first line and an identical ID stream are separate outcomes.

F 整段读取提示，S 将最后一个 token 单独输入。以 S 接收 F 的选择为例，S 从空缓存开始，在第一次分歧时发出 F 的 ID，并将这个 ID 送入下一步，沿用自己的缓存。如果换入的 ID 已满足停止条件，就直接结束，单独统计。反向同理。逐个 ID 相同要求连停止步也一致，首行回答正确则另计。

**Why count later overrides?** Fix the recipient schedule and one deterministic single-step decoder, including the same stop rules and tie handling. For a valid target output y, run that decoder on each prefix of y and record the steps where its greedy choice differs from the next target ID. Every exact replay must visit each of those prefixes, so it must replace each recorded choice. Conversely, replacing exactly those choices recovers every prefix by induction. This makes the recorded set the unique smallest set of ID replacements for that trajectory. It says nothing about the fewest changes needed to pass a text scorer. Computing all positions in a batched forward pass could use a different prediction function. We use one decoding step at a time.

**为什么记录后续替换？** 固定接收方的输入方案、确定性单步解码器、并列处理和停止规则。沿参考序列逐步走，记录贪心预测不同的位置。任何精确复现都必经这些前缀，因此每一处都必须换。反过来，只换这些位置就能逐步得到全部参考前缀。这个最小集合只针对完整 ID 序列。要通过文本评分，可能无需复现所有 ID。整段并行计算可能改变预测函数，因此这里逐步重放。

## Run on one CPU · 本机复现

Use the files and versions in the [family study](../family/README.md). Replace QWEN and SMOL with their respective paths. If earlier raw case files are available, add the corresponding --baseline directory to compare every natural run before substitutions. The original runs used this option. Keep the raw folders separate from the public export.

使用同文实验固定的文件与版本。QWEN 和 SMOL 分别为两个本地目录。若有先前的逐条原始记录，在两次采集时各加上对应的 --baseline 目录，逐条比较自然生成。首次采集采用该设置。原始目录与导出目录分开。

~~~sh
python -m veritas.replay --qwen QWEN --name qwen --out RAW/replay-qwen
python -m veritas.replay --qwen QWEN --smol SMOL --name smol --out RAW/replay-smol
python -m veritas.replay_audit --qwen QWEN --smol SMOL --raw RAW --out EXPORT
~~~

Each pair starts with two natural outputs. Different sequences trigger four further runs, two directions with one substitution and two with all necessary substitutions. In an overrides list each pair stores the one-based position and the greedy ID before substitution. The emitted ID is in token_ids at that position. The export checks stop positions against the tokenizer. A later offline review can check recorded first-line scores, lengths, control fields and consistency of the two forced runs without a model. Proving what the model predicted at every later step requires running it again.

每对先跑两次自然生成。ID 序列不同才增加四次生成，两个方向各做一次单步替换和一次全路径替换。overrides 每项是从一开始的步号与替换前的原预测，实际发出的 ID 在 token_ids 对应位置。导出时用分词器核对提前停止。离线复算可检查已记录的首行得分、长度、自然对照及两种干预的一致性。验证每一步的真实预测仍需重跑模型。

## Related experiments · 相近工作

- [The Integer Alibi, pp. 2 and 7](https://arxiv.org/pdf/2608.13756) uses teacher forcing to localize numerical differences across kernels. 该研究用固定前缀区分不同内核的局部数值差异。
- [HEAL, pp. 3 and 18](https://arxiv.org/pdf/2606.21023) aligns token histories to measure numerical errors. 该研究对齐 token 历史后测量数值误差。
- [Precision changes in agents, p. 26](https://arxiv.org/pdf/2610.24346#page=26) studies interventions on whole actions. 该实验包含整步动作的替换。

Here we compare two prefill schedules on a fixed export, counting how often one substitution restores every remaining ID in each direction. 我们在同一导出上比较两种预填充方案，分别统计双向单次替换之后完整复现的次数。

AI assisted with design, literature search, code and writing. 设计、检索、代码及写作使用 AI 辅助。
