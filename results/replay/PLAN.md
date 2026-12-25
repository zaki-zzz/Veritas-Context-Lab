# One changed choice, then greedy again · 只换一步，然后继续贪心生成

Exploratory follow-up to the [matched texts](../family/README.md). We have already seen the natural outputs. We fix the intervention before collecting any forced continuations.

Rebuild all 120 texts on each pinned export with the same tokenizer and CPU settings. Run full and split prefill from empty caches. Compare the natural trajectories with the saved token IDs. For each pair with different IDs use **both directions**, including equal scores. Within the same export let one schedule supply the reference and let the other keep its own cache. Start each run from scratch.

1. Substitute the reference ID only at the first mismatch. Resume greedy decoding immediately.
2. Separately follow the entire reference path. Record each step at which the recipient's own greedy ID on that prefix disagrees. Count every such substitution including a stop. Under deterministic decoding these are exactly the positions one must override to reproduce the complete ID sequence.

Count exact reproductions after one change. Separate references that end at the substituted ID from those with at least one further prediction. For initially different scores count how often a wrong answer becomes correct and vice versa. Include cases where a single change alters a score that agreed naturally. A forced reference ID requires oracle access to a second run. Report matched observations without treating directions or positions as independent samples.

[Prior work on precision changes in agents, Appendix](https://arxiv.org/pdf/2610.24346#page=26) includes substitutions at divergent actions. [Patodiya](https://arxiv.org/abs/2609.04748) measures output changes under cache reuse. Here the unit is a generated ID on one fixed export, with the prompt processing schedule varied.

## 中文

已看过自然输出，在收集干预数据前固定方案。两个导出各复用 120 条提示，先核对整段和分段输入的自然输出与原始 ID。只要 ID 序列有分歧，就做双向干预，同分也纳入。每次清空缓存，保留接收方自己的预填充方式和后续状态。

第一组只在首次分歧时换成对方的 ID，此后继续贪心生成。第二组沿对方整条路径逐步预测，记录必须替换的所有位置，包括停止步。分别统计一次替换后全序列相同、仍有后续预测、替换即停、由错转对、由对转错和原先同分却被改变的数量。这些重放需要事先取得另一条输出，双向结果与同一目标的两种位置属于配对观测。

AI-assisted protocol / AI 辅助设计。
