# Nine digits after the boundary · 分词边界后的第九位

[Interactive explorer](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/equal/?en&mask=4) · [中文交互图](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/equal/?zh&mask=4) · [Plan before inference / 采集前方案](https://github.com/zaki-zzz/Veritas-Context-Lab/blob/12901cded8cfd358cf6e8bab58aae90bd3a8f5da/results/replay/MATCHED-PLAN.md) · [Exploratory follow-up / 追加设计](../TRANSPLANT-PLAN.md)

For the answer AA3278879876, give Qwen the prefix through the ninth digit. Start with [␣A][A] or [␣][AA], then feed each digit separately. The text, number of tokens, positions and next target all match. With L both schedules predict 6. With R, whole prefill predicts a newline while split prefill predicts 6. This is row 1. Row 2 moves the answer to the middle and both spellings agree at this step.

答案 AA3278879876 的开头分为 [␣A][A] 或 [␣][AA]，随后逐个给出数字。空格用 ␣ 表示。给出第九位后，L 的整段与分段读入都选 6。R 的整段选择换行，分段选 6。两种分词的文字、长度、位置与下一目标均相同。第 2 条把答案移到中间，两种编码在这一步均无分歧。

## 68 prompts · 68 条提示

Read the entire prompt at once or hold back its last token for a separate call. Within each spelling, ask whether greedy next-token choices differ across these schedules. A change compares the resulting two yes/no answers. Keep supplying the correct answer prefix even when the choices are wrong. The primary comparison covers nine predictions per prompt, after one to nine shared digits. The first digit has a different immediate predecessor, so we report it separately. Across two quantized CPU exports we collected 544 paths and 7,072 greedy choices, including the initial two IDs and newline predictions.

整段一次读完提示，分段将末 token 单独读入。每种分词内部先比较两种读法是否给出不同首选。只有比较结果从一致到分歧或反向变化，才算一次改变。即使模型选错，也继续给正确前缀。主指标只看已给出 1 到 9 个共同数字的情况。首位之前的 ID 不同，因此单列。两款 CPU 量化导出共新增 544 条轨迹、7,072 次贪心选择，包含开头两个 ID 和换行的预测。

|Export 导出|Digits given 已给位数|L only 仅 L 分歧|R only 仅 R 分歧|Both 均分歧|Neither 均一致|Changes 改变|
|---|---:|---:|---:|---:|---:|---:|
|Qwen2.5 0.5B|1–9|18|10|9|575|28 / 612|
|SmolLM2 360M|1–9|0|0|0|612|0 / 612|
|Qwen2.5 0.5B|0|0|2|0|66|2 / 68|
|SmolLM2 360M|0|0|0|0|68|0 / 68|

Qwen changed at 28 positions in 22 prompts across 18 of 34 seeds (4.575%). The signed L minus R rate is +1.307 percentage points. When omitting each seed with both insertion points, the change rate ranges from 3.872% to 4.714%. Forty positions changed a chosen ID in at least one schedule, including twelve that preserved the agreement status. SmolLM2 had no change in agreement or choice across the four paths at any digit. All four paths chose the same wrong ID twice, on [row 4](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/equal/?en&model=smol&row=4&given=1#rows) and row 18.

Qwen 在 34 个种子中的 18 个、共 22 条提示上改变了 28 个位置，改变率 4.575%。分歧率按 L 减 R 只有 +1.307 个百分点。整组剔除任一种子的两个插入位置后，改变率范围为 3.872% 至 4.714%。有 40 处至少一种读法的首选 ID 改变，其中 12 处的一致性状态保持不变。SmolLM2 在所有数字位置的四条轨迹都选了同一 ID。其中[第 4 条给出 1 位后](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/equal/?zh&model=smol&row=4&given=1#rows)和[第 18 条给出 9 位后](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/equal/?zh&model=smol&row=18&given=9#rows)四条都错。

These are descriptive ranges over 34 synthetic codes. Each letter pair has a single suffix and archive context. No free-generation accuracy or maximum context size follows from the conditional choices. The two exports use different models and tokenizers.

范围描述 34 个合成答案。每对字母只有一个后缀和档案背景。这里测量给定前缀下的选择，无法由此推断自由生成的正确率或最大上下文。两个导出还使用不同的模型和分词器。

## A cache exchange that looked harmless · 整块交换会漏掉什么

After seeing early Qwen results, we chose AA and the last pair FF with both insertion points. Under each schedule, use a common prompt cache. Take the two letter slots from L or R and the earlier digit slots independently from L or R in every layer. Feed only the current digit. Discard each hybrid output before the next step. Unmodified choices match the original collector. Swapping the empty block before digit one has no effect. Neither FF case showed any schedule disagreement over the nine steps on either export. SmolLM2 also showed none on AA.

初看 Qwen 结果后选了 AA 和末组 FF，各保留两个插入点。每种读法内核对提示缓存逐位相同，再在所有层分别选择两个开头位置及此前数字位置的缓存来源。只输入当前数字，混合缓存不传给下一步。自然轨迹与原采集一致。数字历史为空时切换来源没有影响。两款模型在 FF 的两个位置、九步和四种组合上都没有出现分歧。SmolLM2 的 AA 也没有。

On row 1 after nine digits, exchanging the two letter slots leaves agreement unchanged if all eight earlier digit slots come from L, and leaves disagreement unchanged if they all come from R. The four block settings motivated a finer, exploratory check. Vary the eight previous digit slots individually. In 119 of 256 matched pairs the letter exchange now changes agreement, with 76 gains and 43 losses of disagreement. In states 4 and 5 only digit slot two comes from R among the digits. Toggle AA to reproduce the change. Across all 512 settings, both schedules chose 6 in 205, newline in 106, and different IDs in 201.

第 1 条给出九位后，前八个数字的缓存全来自 L 时，换开头两位仍然一致。全来自 R 时，换完仍分歧。于是进一步逐位枚举前八个数字。此时 256 组配对里有 119 组因交换开头而改变，其中新增分歧 76 组、消失 43 组。在组合 4 与 5 中，数字只有第二位来自 R。点击 AA 可以切换两种结果。512 个组合中，205 个都选 6，106 个都选换行，201 个分歧。

These settings share a single prediction. Only the two uniform assignments come from the two unmodified histories. The digit caches depend on the earlier letter tokens. A mixed state may never occur in natural decoding. A further replay on both AA prompts checked the top two scores. Separating and recombining the unchanged cache reproduced every score and the returned cache bit for bit in 72 comparisons.

这些设置均针对同一个预测。仅全 L 和全 R 是原本的两条轨迹。数字缓存已受前面的字母影响，混合状态可能不会在自然生成中出现。两条 AA 的 Qwen 分数复测另做了 72 次原样重组检查，完整分数向量和返回缓存逐位一致。

## Related work · 与已有工作的区别

[Earlier comparison](../segment/RELATED.md) · [KV-cache patching, pp. 2–5](https://arxiv.org/pdf/2610.41480#page=2) · [Implementation](https://github.com/JonasLoos/kv-patching) · [CacheBlend](https://arxiv.org/abs/2405.16444) · [KV-Fold, p. 5](https://arxiv.org/pdf/2605.12471#page=5)

Cache exchange, alternative tokenization and prefill agreement all have precedents. Here the comparison fixes the length of two supplied histories within a single export. One selected prediction then tests sensitivity to the source of each cache region. The literature and repository search does not establish priority.

已有研究分别涉及缓存交换、不同分词和分块读入一致性。这里在同一个导出中固定两条历史的长度，并在一个选定的预测位置逐块改变缓存来源。中英文文献与代码检索尚不能确认首创性。

## Two hosts · 两台主机

The [Ubuntu report](ubuntu.json) from Devin matches the Windows SHA-256 for the 68 SmolLM2 records. These cover 272 paths and 3,536 choices, including cache lengths. Use [this commit](https://github.com/zaki-zzz/Veritas-Context-Lab/tree/62c85afaa3fc79027a726d2e5598f2c34cf171a1) and add --only smol to the collection command. Hash veritas.format_audit.encode(rows) in numeric file order. The remote report supplies the digest, counts and environment. This check excludes Qwen, tensors, timing and interventions.

Devin 的 Ubuntu 复跑报告与 Windows 的 68 条 SmolLM2 记录摘要相同，覆盖 272 条轨迹和 3,536 次选择。按文件号排序后用紧凑 JSON 编码，包含缓存长度。远端提供环境、计数和摘要。此次跨主机比对范围限于 SmolLM2 主实验，未比较完整张量、耗时、缓存干预或 Qwen。

## Data and checks · 数据和核查

[Inputs](inputs.jsonl) · [Qwen](qwen.jsonl) · [SmolLM2](smol.jsonl) · [Summary](summary.json) · [Qwen swaps](qwen-patch.jsonl) · [SmolLM2 swaps](smol-patch.jsonl) · [Scores](scores.json) · [512 assignments](cube.json) · [Matched counts](edges.json)

Run from the repository root. The first two commands use standard Python. For inference use the [fixed environments and models](../../family/README.md), a scratch checkout and empty output directories. Bit zero picks the initial pair. Bits one to eight pick the previous digits in time order. A set bit means R. Recalculating from saved choices does not rerun inference or reconstruct omitted tensors.

从仓库根目录运行。前两条只需 Python 标准库。重新推理时在独立副本中使用固定的模型、环境和空输出目录。最低位控制开头两个位置，位 1 至 8 按时间顺序选择数字来源，置位代表 R。离线复算不重建模型张量。

~~~text
python -m veritas.equal_audit
python -m veritas.equal_view
python -m veritas.equal_run --qwen QWEN --smol SMOL --out RAW
python -m veritas.equal_patch --qwen QWEN --smol SMOL --out PATCH
python -m veritas.equal_cube --qwen QWEN --smol SMOL --out CUBE
python -m veritas.equal_scores --qwen QWEN --smol SMOL --out SCORES
python -m veritas.equal_audit --qwen QWEN --smol SMOL --source RAW --patch PATCH
python -m veritas.equal_view --cube CUBE --scores SCORES --write
~~~

AI assisted with design, code, experiments, analysis and writing. 设计、代码、运行、分析及写作均使用了 AI 辅助。
