# Can one forced choice restore the rest of an answer?
# 只换一步，后面能自行恢复吗？

[A leading space across 120 prompts · 120 条提示的前导空格实验](format/README.md)

[Walk through each swap](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/) · [交互逐步查看](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/?zh) · [Counts / 汇总](summary.json) · [Qwen](qwen.jsonl) · [SmolLM2](smol.jsonl)

**A stop can look like a recovery.** One substitution reproduced the reference sequence in 101/176 Qwen directions. In 46 of these, the substitution itself ended the answer. When the model had to predict at least one more token it followed the reference to the end in **55/130 (42%)**. SmolLM2 did so in **63/86 (73%)**. The sets of divergent prompts differ between exports.

**换完就停，会让复现看起来更容易。** Qwen 有 101/176 个方向只换一步便得到完整参考序列，其中 46 次换完即停。只看至少还需再预测一步的情况，Qwen 有 **55/130（42%）** 走到相同结尾，SmolLM2 有 **63/86（73%）**。两个导出发生分歧的提示集合不同。

|Observation / 观测|Qwen2.5 0.5B|SmolLM2 360M|
|---|---:|---:|
|Different ID sequences / 生成 ID 有分歧的提示|88/120|58/120|
|Exact after one swap, both directions / 双向单步完整复现|101/176|93/116|
|Swap ends response / 换完直接停止|46/176|30/116|
|Exact with a continuation / 仍需预测时完整复现|55/130|63/86|
|Wrong becomes right given a correct reference / 参考答对时由错转对|13/18|22/24|
|Right becomes wrong given a wrong reference / 参考答错时由对转错|18/18|24/24|
|Both initially wrong, now right / 双方原本都错，换后答对|1/138|3/68|
|Both initially right, now wrong / 双方原本都对，换后答错|0/2|No cases / 无样本|

The last four rows score only the first line and include stops. Even among directions requiring another prediction, all 17 Qwen and 12 SmolLM2 correct recipients lost their correct answer after taking the first different ID from a wrong reference. Only 4 and 9 respectively reproduced that wrong sequence exactly. A single step can change correctness without controlling the rest of the response.

末四行按首行评分，含直接停止。即使只看需要继续预测的情况，原本答对的接收方借用错误参考的首个分歧 ID 后，Qwen 的 17 次和 SmolLM2 的 12 次全部变错，其中分别只有 4 次、9 次完整复现了错误参考的输出。改变正误和决定整段输出是两回事。

We reused 120 synthetic texts (60 codes at two positions, 20 seeds) on both exports. All 480 fresh natural outputs matched the earlier 6,534 generated IDs. We then have four intervention runs per divergent pair, 584 total, for **1,064 generations**. The two directions share an input. The reference comes from another run and may itself be wrong. A separate Ubuntu check of the first 12 SmolLM2 pairs matched the Windows SHA-256 over their compact JSON lines including LF, 6fe4c2ddd6f831fb760361b83263dd70ce7748b1901a052360cd9a3256265f95. Run **python verify_results.py** from the repo root to recompute the counts and compare the viewer data.

两个导出复用相同的 120 条合成文本（20 个种子、60 个代码各放两个位置）。480 条自然对照的 6,534 个生成 ID 均与早先记录相同。146 对分歧各做四次干预，共 584 次，合计 **1,064 次生成**。同一对的两个方向共享输入，参考来自另一次运行，也可能答错。Ubuntu 独立复跑 SmolLM2 前 12 对，逐行紧凑 JSON（含 LF）的摘要与 Windows 相同。在仓库根目录运行 **python verify_results.py** 可复算统计并核对交互页数据。

[How long does agreement last? · 换完能一致多久？](HORIZON.md)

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

- [MarginGate, §2.5 and Table 5](https://arxiv.org/pdf/2605.30218#page=4) counts repairs at known divergences and writes the reference K/V column. Our two directions each retain the recipient's K/V state and exchange only an emitted ID. 该研究在分歧步写入参考缓存列并统计修复次数。这里双向交换输出 ID，各自保留自己的缓存。
- [Du et al., Appendix II](https://arxiv.org/pdf/2609.26621#page=24) intervene on activations and cached states across precisions. We vary the prompt schedule within each export and observe the subsequent greedy IDs. 该文跨精度替换内部激活和缓存，本实验在同一导出内改变提示切分并跟踪后续生成。

- [The Integer Alibi, pp. 2 and 7](https://arxiv.org/pdf/2608.13756) uses teacher forcing to localize numerical differences across kernels. 该研究用固定前缀区分不同内核的局部数值差异。
- [HEAL, pp. 3 and 18](https://arxiv.org/pdf/2606.21023) aligns token histories to measure numerical errors. 该研究对齐 token 历史后测量数值误差。
- [Precision changes in agents, p. 26](https://arxiv.org/pdf/2610.24346#page=26) studies interventions on whole actions. 该实验包含整步动作的替换。

Here we compare two prefill schedules on a fixed export, counting how often one substitution restores every remaining ID in each direction. 我们在同一导出上比较两种预填充方案，分别统计双向单次替换之后完整复现的次数。

AI assisted with design, literature search, code and writing. 设计、检索、代码及写作使用 AI 辅助。
