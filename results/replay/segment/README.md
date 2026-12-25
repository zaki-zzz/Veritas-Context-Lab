# Same text, two token sequences · 相同文字，两种编码

[Comparison with earlier work / 与已有工作的区别](RELATED.md) · [Plan committed before inference / 推理前方案](https://github.com/zaki-zzz/Veritas-Context-Lab/blob/191240aac62df970387c871458761a3036fd257b/results/replay/SEGMENT-PLAN.md) · [Collector / 采集](../../../veritas/segment_run.py) · [Audit / 核查](../../../veritas/segment_audit.py)

[Inspect each prediction](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/segment/?en&set=development&row=1) · [对照每次预测](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/segment/?zh&set=development&row=1)

## Fresh prompts · 独立新样本

**The Qwen increase did not repeat.** Going from C to B shifted the mean by +2.551 percentage points in development and −0.011 on fresh prompts. On [fresh prompt 30](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/segment/?en&set=fresh&row=30&after=3), each encoding yielded one disagreement in five positions. C disagreed after three characters and B after nine. Both rates are 20%.

**Qwen 在旧样本上的升幅没有复现。** 从 C 改为 B，提示等权差值在开发组为 +2.551 个百分点，在新组为 −0.011 个百分点。以[新组第 30 条](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/segment/?zh&set=fresh&row=30&after=3)为例，五个位置里两种编码都只出现一次分歧。C 在给到第三个字符后发生，B 在[第九个字符后](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/segment/?zh&set=fresh&row=30&after=9)发生。两个分歧率都是 20%。

The 120 new prompts use 20 fresh seeds. Sixty letter starts from 18 seeds have distinct B and C sequences on both exports, yielding 492 shared positions. All 60 digit starts reused B for C. Across both exports we ran 1,200 fresh paths with 13,760 choices from empty caches. Together with the development extension this adds 1,384 paths and 15,936 choices. The earlier 960 paths are reused, excluded from these totals.

120 条新提示来自 20 个新种子。其中 60 条以字母开头，覆盖 18 个种子，两模型中 B 与 C 编码均不同，共 492 个对齐位置。另 60 条数字开头，C 直接复用 B。新组共 1,200 条空缓存轨迹、13,760 次选择。加上开发组补测，本轮共新增 1,384 条轨迹、15,936 次选择。之前复用的 960 条未重复计算。

|Export 导出|A|B|C|B − C (pp 百分点)|Leave one seed out 逐种子剔除|
|---|---:|---:|---:|---:|---:|
|Qwen2.5 0.5B|4.749%|4.358%|4.369%|−0.011|−0.458 to +0.420|
|SmolLM2 360M|0.208%|0.661%|0.185%|+0.476|+0.246 to +0.529|

Qwen had 14 B-only disagreements, 12 C-only, eight in both and 458 in neither. The 26 changes span 20 prompts. The rate rose on nine, fell on eight and tied on 43. Pooling positions would give **+2/492**, reversing the sign of the prompt-weighted contrast. On SmolLM2 the increase came from just [two](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/segment/?en&set=fresh&m=smol&row=71&after=9) [positions](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/segment/?en&set=fresh&m=smol&row=115&after=5) in different seeds. One more position disagreed in both.

Qwen 仅 B 有分歧 14 处，仅 C 有 12 处，两种都有 8 处，两种都无 458 处。26 处变化分布在 20 条提示中，按提示统计有 9 条上升、8 条下降、43 条持平。合并所有位置会得到 **+2/492**，与预定提示等权结果符号相反。SmolLM2 的上升只来自不同种子的[两条](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/segment/?zh&set=fresh&m=smol&row=71&after=9)[记录](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/segment/?zh&set=fresh&m=smol&row=115&after=5)，另有 1 处两种编码都有分歧。

On all 120 new prompts, the original B minus A contrast was −0.023 pp for Qwen and +0.015 pp for SmolLM2. Both omission ranges cross zero. In a supplementary check, the Qwen B minus C difference was −3.333 pp at the earliest shared boundary and +0.490 pp at subsequent positions.

在全部 120 条新提示上，原来加空格与不加空格的比较 B 减 A 为 Qwen −0.023、SmolLM2 +0.015 个百分点，逐种子剔除范围均跨零。补充分析中，Qwen 的 B 减 C 在首个共同位置为 −3.333 个百分点，后续为 +0.490 个百分点。

[Inputs / 输入](fresh/inputs.jsonl) · [Qwen](fresh/qwen.jsonl) · [SmolLM2](fresh/smol.jsonl) · [Positions / 逐位置](fresh/positions.jsonl) · [All contrasts / 全部比较](fresh/summary.json)

## A development example · 旧样本示例

In [prompt 40](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/format/?en&row=40), Qwen can receive the prefix ` C` as a single token or as a space followed by C. With the joint token, processing the prompt in one pass and reading the last prompt token separately gave **different** next choices after C. With the two tokens, the schedules **agreed** there. After C9, they disagreed under both encodings.

以[第 40 条](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/format/?zh&row=40)为例。Qwen 可以把「空格加 C」当成一个 token，也可以先给空格再给 C。合在一起时，整段读入提示与单独读入提示末 token，在 C 之后给出了不同的下一步预测。拆开时，两种读入方式在这里一致。给到 C9 后，两种编码下都出现了分歧。

**A** encodes the code and newline. **B** encodes a space, the code and newline together. **C** prepends the single space ID to A. B and C have identical decoded text. At each common boundary after 1 to 11 code characters we record whether the two prefill schedules disagree on their greedy next choice. We supply the correct continuation even when the model would choose something else. Each rate averages positions within each prompt and then gives each prompt equal weight.

**A** 编码答案及换行，**B** 先加空格再整体编码，**C** 在 A 的 token 前插入单独的空格 ID。B 与 C 解码文字相同。在已给出 1 到 11 个字符后，只取两个模型三种编码都有的边界，记录两种读入方式的贪心选择是否相同。模型选错后仍提供正确前缀。先在每条提示内求平均，再对提示等权。

## Development · 旧样本

We reused A and B from the [120 earlier prompts](../format/README.md). In 74 digit starts, B and C had the same IDs. In all 46 letter starts, the two encodings differed on both exports. These 46 prompts contribute 392 shared positions across 16 of 20 seeds. We ran 184 new paths from empty caches, logging 2,176 choices.

前 120 条沿用已发布的 A 和 B。74 条数字开头的提示中 B 与 C 的 ID 完全一致，仅剩的 46 条字母开头在两个模型上编码都不同。这 46 条来自 20 个种子中的 16 个，共 392 个对齐位置。本轮用空缓存新增 184 条轨迹、2,176 次预测。

|Export 导出|A|B|C|B − C (pp 百分点)|Leave one seed out 逐种子剔除|
|---|---:|---:|---:|---:|---:|
|Qwen2.5 0.5B|3.418%|5.642%|3.091%|+2.551|+2.000 to +3.049|
|SmolLM2 360M|0.552%|0.552%|0.794%|−0.242|−0.278 to 0|

On Qwen the rate rose on 13 prompts, fell on five and stayed the same on 28, going from C to B. Disagreements occurred at 16 positions only in B, six only in C and six in both. On SmolLM2 just one C-only disagreement disappeared, after eight characters of AC14E845FF63 at the middle insertion.

从 C 改为 B，Qwen 有 13 条提示分歧增加、5 条减少、28 条不变。仅 B 分歧的有 16 处，仅 C 有 6 处，两种都有 6 处。SmolLM2 只消失了一处分歧，出现在中间插入 AC14E845FF63 并给出前八个字符后。

[Inputs / 输入](development/inputs.jsonl) · [Qwen](development/qwen.jsonl) · [SmolLM2](development/smol.jsonl) · [Positions / 逐位置](development/positions.jsonl) · [All contrasts / 全部比较](development/summary.json)

## Exploratory split · 补充分析

At the first shared boundary of each of these 46 prompts, Qwen had five disagreements unique to B and none unique to C. Across the remaining 346 positions, it had eleven unique to B and six unique to C. The corresponding prompt-weighted differences are +10.870 and +1.426 percentage points. SmolLM2 had no first-boundary change. Its sole change came later. This split was added after inspecting the development results. [Rebuild it](../../../veritas/segment_view.py) with python -m veritas.segment_view.

单独检查这 46 条提示的首个共同位置，Qwen 仅 B 分歧的有 5 处，仅 C 为零。在余下 346 个位置，两个数字分别为 11 和 6。提示等权差值分别为 +10.870 和 +1.426 个百分点。SmolLM2 唯一的变化出现在后续位置。这项检查在看到开发组结果后加入。

## SmolLM2 on two hosts · 跨主机复跑

The two [Ubuntu digest reports](ubuntu.json) match the Windows exports across **692 new paths and 8,048 choices**. Devin ran the public [collector](https://github.com/zaki-zzz/Veritas-Context-Lab/tree/c33dc3f2e2e6f0a99b5a07d2a3239216c0acff1d) with --only smol, using the pinned libraries on Ubuntu 22.04.5, Intel Xeon, Python 3.13.18. It resumed from 183 verified records after a time limit. The Windows host used an i9-13900H and Python 3.13.7. Each block hashes 120 records in order, including rows containing only the prompt identifier. Use compact sorted-key ASCII JSON plus LF per row. These checks cover stored predictions and cache lengths. The reports omit scores, cache tensors and timing.

Ubuntu 两段摘要与 Windows 导出相同，覆盖 **692 条新增轨迹和 8,048 次选择**。Devin 使用上方固定版本，首次命令超时后从已核对的 183 行继续。开发组包含 74 行只有提示摘要的记录，这些行只参与整组核对，未额外执行推理。远端返回分组摘要、数量与环境，本仓库保留 Windows 逐行记录。没有比较完整分数、缓存内容或速度。

~~~
python -m veritas.segment_host
python -m veritas.segment_host --raw RAW/smol
~~~

## Interpretation and reproduction · 解读与复算

The comparison holds visible text and the next target ID fixed within each export. A different ID history can change token count, positions and cache contents together. The ranges show sensitivity to omitting entire seeds. They are not confidence intervals. Agreement can include the same wrong choice. No free-generation accuracy is inferred here.

同一导出内固定可见文字与下一目标 ID，先前 ID 的改变仍可能同时影响 token 数、位置与缓存。区间表示剔除整个种子后的变化范围，不能当作置信区间。两种读入方式也可能一致选错。此处仅测给定答案前缀下的选择。

Run the first command from the repository root with standard Python. To reproduce the traces, use a scratch checkout with the [pinned models and libraries](../../family/README.md) and an empty RAW directory. The collector also runs the fresh cohort. A new process can resume completed records from the same directory. The offline audit validates alignment and recorded choices for shared prefixes. Independent confirmation of the actual choices requires inference.

第一条在仓库根目录离线运行。重新推理时在单独的工作副本里放好固定版本文件，使用空的 RAW 目录。采集会继续运行新样本，重启同一命令可复用完成的记录。离线核验检查边界和相同前缀下的选择一致性，独立确认模型输出需重新推理。

~~~
python -m veritas.segment_audit
python -m veritas.segment_run --qwen QWEN --smol SMOL --out RAW
python -m veritas.segment_audit --source RAW --qwen QWEN --smol SMOL
python -m veritas.segment_view --write
~~~

AI assisted with design, code, execution, analysis and writing. 设计、代码、执行、分析与写作使用了 AI 辅助。
