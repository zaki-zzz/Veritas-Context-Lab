# When shared tokens change the winner · 相同的前缀如何改变首选

[Try it](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/cancel/?en&row=1&pair=46) · [中文交互图](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/cancel/?zh&row=1&pair=46) · [Plan before inference / 采集前方案](https://github.com/zaki-zzz/Veritas-Context-Lab/blob/195f07ce5d86f35efbdc4ad4446a2008d96ab0d8/results/replay/CANCEL-PLAN.md) · [Raw inputs / 输入](../equal/inputs.jsonl)

**Qwen picks 4 or 6 on the same ten forward passes.** In prompt 1, the target is AA3278879876. Score only the last digit and newline and 6 leads 4 by 4.1335 nats. Score the eleven shared targets too and they favor 4 by 5.9596 nats. That turns a loss into a lead of 1.8262 nats. Open the chart and select “Exclude final digit” to see the effect of changing which positions set the quantization ranges.

**同样的十次推理，Qwen 可以选 4，也可以选 6。** 第 1 条提示的正确答案为 AA3278879876。只算末位和换行，6 比 4 高 4.1335。再算前面完全相同的 11 项，4 从中多得 5.9596，最终反超 1.8262。单位是自然对数。交互图可切换到「排除末位」，观察改变动态量化范围的效果。

## One change at a time · 一次只改一项

Take 34 codes at two insertion positions from [the earlier study](../equal/README.md). For each prompt we use spelling L and try digits 0–9. A candidate is the same eleven token IDs, then one digit and a newline. Each call starts with an empty cache and reads through the final digit. Its last thirteen output vectors score the thirteen targets. The newline is a prediction target only. We do not generate answers. The prefix and correct first nine digits are given.

沿用原实验的 34 个编码，每个放在开头和中段，各形成一条提示。固定 L 分词，给定正确前九位数字。每条提示试遍末位 0 到 9。每次从空缓存开始，输入截至末位，最后 13 行输出各预测一个目标。换行只参与计分。这是给定前缀的候选排序实验。

|Symbol 符号|What it scores|含义|
|---|---|---|
|C|Eleven shared targets|11 个共同目标的对数概率之和|
|S|Final digit D plus newline E|末位 D 与换行 E 两项之和|
|J|C + S on those same outputs|加回共同项，模型输出完全不变|
|P|Digit only, one extra call per prompt ending before the final digit|每条提示单独重算共同前缀，从同一行取十个末位分数|
|R|P + E, retaining each original newline score|前缀末位分数加原候选的换行分数|

## Reversals and choices · 换序与首选

**Primary comparison J → S.** A prompt counts once if at least one of 45 pairs strictly reverses. The threshold column requires both absolute margins to exceed 0.000001. “Top” counts changes in the set of best digits. Each placement has 34 prompts, or two for FP32. The same code can contribute twice to the prompt count. † marks the edited graph with the last input excluded from scale estimation. Other rows use unmodified exports.

**主比较 J → S。** 每条有 45 对候选，至少一对严格换序就计一条。阈值列要求两个分差的绝对值都超过百万分之一。「首选」统计最高分集合改变的提示数。每个位置有 34 条提示，全精度对照每个位置有 2 条。† 表示改图后估计量化范围时排除最后一位。其余行使用原始导出。

|Export 导出|Prompts 提示|Codes 编码|0%|50%|Pairs 换序对|Above threshold 过阈值|Top 首选|
|---|---|---|---|---|---|---|---|
|Qwen2.5 0.5B|48/68|29/34|24|24|263|263|4|
|Qwen2.5 0.5B †|0/68|0/34|0|0|0|0|0|
|SmolLM2 360M|55/68|31/34|26|29|398|398|1|
|SmolLM2 360M †|0/68|0/34|0|0|0|0|0|
|Qwen FP32|0/4|0/2|0|0|0|0|0|

### All changes of first choice on original exports · 原图中首选变化的全部案例

The last column moves the scoring boundary one target at a time, collapsing consecutive repeats. The final digit and newline always count. The last column and the boundary sweep below are exploratory.

末列从 J 开始，每次少算一项共同目标，直到 S。连续相同的首选合并显示。末位和换行始终计分。这项逐位分析属于看到部分结果后增加的探索。

|Export 导出|Row 行|Answer 答案|Position 位置|J|S|R|Path 首选轨迹|
|---|---|---|---|---|---|---|---|
|Qwen2.5 0.5B|[1](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/cancel/?model=qwen&row=1)|AA3278879876|0%|4|6|6|4 → 6|
|Qwen2.5 0.5B|[20](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/cancel/?model=qwen&row=20)|BD5495350221|50%|4|1|1|4 → 3 → 1|
|Qwen2.5 0.5B|[39](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/cancel/?model=qwen&row=39)|DB5976839555|0%|1|5|5|1 → 5|
|Qwen2.5 0.5B|[62](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/cancel/?model=qwen&row=62)|FC9977294090|50%|7|0|0|7 → 0|
|SmolLM2 360M|[18](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/cancel/?model=smol&row=18)|BC5477205557|50%|5|7|7|5 → 7|

### Where did the correct digit rank? · 正确末位排第几？

J, S, R and P count outright wins among ten digits. Rank is one plus the number with strictly greater scores. Gains and losses are for J → S. The [summary](summary.json) gives all ten rank frequencies by placement and the [explorer](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/cancel/?zh) gives individual ranks.

J、S、R、P 各列统计正确末位独占第一的提示数。名次为分数严格更高的候选数加一。新增和丢失首位按 J → S 计算。汇总文件按位置列出十个名次的频数，交互图可逐条查看。

|Export 导出|J|S|R|P|Rank changed 名次变动|Gained 新增|Lost 丢失|
|---|---|---|---|---|---|---|---|
|Qwen2.5 0.5B|62|66|66|66|4|4|0|
|Qwen2.5 0.5B †|66|66|—|—|0|0|0|
|SmolLM2 360M|67|68|68|68|1|1|0|
|SmolLM2 360M †|68|68|—|—|0|0|0|
|Qwen FP32|4|4|4|4|0|0|0|

### Other comparisons · 其他比较

JR and SR include a separate call for P. R is a hybrid reference. It preserves E, which depends on the candidate. Ties in the left and right scores are counted separately. The robust column counts prompts with at least one pair over the threshold.

JR、SR 都用到了额外运行的 P。R 保留各自换行项，不能当作完整逐步解码。平局按左右两个评分方式分别统计。稳健列统计至少有一对换序超过阈值的提示数。

|Export 导出|Scores 比较|Prompts 提示|Pairs 换序对|Robust 稳健提示|Top 首选|Ties 平局对|
|---|---|---|---|---|---|---|
|Qwen2.5 0.5B|JR|49|277|49|4|0 / 0|
|Qwen2.5 0.5B|JS|48|263|48|4|0 / 0|
|Qwen2.5 0.5B|SR|38|130|38|0|0 / 0|
|Qwen2.5 0.5B †|JS|0|0|0|0|0 / 0|
|SmolLM2 360M|JR|59|465|59|1|0 / 0|
|SmolLM2 360M|JS|55|398|55|1|0 / 0|
|SmolLM2 360M|SR|56|257|56|0|0 / 0|
|SmolLM2 360M †|JS|0|0|0|0|0 / 0|
|Qwen FP32|JR|0|0|0|0|0 / 0|
|Qwen FP32|JS|0|0|0|0|0 / 0|
|Qwen FP32|SR|0|0|0|0|0 / 0|

## What changed upstream? · 哪些早期分数变了？

The [96-site](../../scale/README.md) and [128-site](../../family/WINDOW.md) edits retain all input positions for computation. Only ranges omit the last position. Shared and Digit count prompts with more than one SHA-256 digest across the ten candidates for the first eleven entire logit rows and for the entire digit-prediction row respectively. Range is the largest within-prompt range of C. D vs P counts prompts with any digit score different from recomputation. E counts prompts with any newline score different from the unedited model. The latter two checks were added during analysis.

两款改图分别调整 96 和 128 个位置的范围估计，仍计算全部输入行。共同部分与末位两列分别统计候选之间前 11 行完整输出、预测末位的整行输出出现多个摘要的提示数。极差列取每条提示内 C 的极差再取最大值。最后两列是追加分析，分别记录末位分数与前缀重算不同、换行分数与原图不同的提示数。

|Export 导出|Shared 共同部分|Digit 末位|C varies 共同项变化|Range 极差|D vs P|E changed 换行变化|
|---|---|---|---|---|---|---|
|Qwen2.5 0.5B|55|55|55|13.699|55|—|
|Qwen2.5 0.5B †|0|0|0|0|0|55|
|SmolLM2 360M|64|64|64|5.3591|64|—|
|SmolLM2 360M †|0|0|0|0|0|64|
|Qwen FP32|0|0|0|0|0|—|

The full-window graph checks on rows 1, 2, 67 and 68 gave 0 mismatches across 80 comparisons of all thirteen logit rows. The shorter range tests whether the last input can influence earlier scores. It can also change E. Agreement of J and S on the edited graph does not establish which scoring rule is more accurate.

第 1、2、67、68 条同时测试了改图保留全部统计范围的情况。80 次对照中，13 行输出合并摘要不一致的次数为 0。缩短统计范围可以检验末位能否影响早先得分，同时可能改变换行项。因此改图中两种计分结果一致仍不足以判断哪种评分更准确。

## A margin check · 何时能保证首选不变？

If the gap between the two highest S scores exceeds max C − min C, no challenger can overcome that gap when C is added. This sufficient condition compares endpoints only. Intermediate steps may drop terms that offset one another. “Return” counts prompts that leave and return to the initial top set. “Max” is the largest number of changes along one path.

若 S 的前两名分差大于 C 的极差，加回 C 时任何候选都无法反超。该充分条件只约束两端。中间可能有正负贡献互相抵消。「返回」统计中途首选变化、最终回到起点的提示数。「最多」是同一条提示沿途变动次数的最大值。

|Export 导出|Any change 沿途变动|Return 返回|Max 最多|Bound holds 满足充分条件|
|---|---|---|---|---|
|Qwen2.5 0.5B|4|0|2|53|
|Qwen2.5 0.5B †|0|0|0|68|
|SmolLM2 360M|1|0|1|67|
|SmolLM2 360M †|0|0|0|68|
|Qwen FP32|0|0|0|4|


## Prior work and scope · 已有成果与本次范围

[Xie et al., Figure 2, Table 1 and Appendix, p. 18](https://arxiv.org/pdf/2609.39816) already report likelihood-based answer changes on OpenBookQA and ARC-Easy after replacing future text under low-precision fast matrix multiplication. [Retsinas et al.](https://aclanthology.org/2026.emnlp-main.2432/) study noncausal cross-position statistics in training. [Quantamination](https://arxiv.org/abs/2604.26505) studies cross-example effects. Those observations motivate a narrower test. On two batch-one ONNX exports we keep each candidate's logits fixed and move only the start of the score. The variants differ at a single final input ID. The edited-graph runs are separate interventions.

[Xie 等](https://arxiv.org/abs/2609.39816) 已在真实选择题上展示低精度快速矩阵乘法下替换后文会改变似然评分的首选。[Retsinas 等](https://aclanthology.org/2026.emnlp-main.2432/) 研究训练中的跨位置统计。[Quantamination](https://arxiv.org/abs/2604.26505) 研究同一批内不同样本的相互影响。这里每次输入一条，候选只差一个末位 ID。主比较使用每个候选原有的同一组输出，只移动计分起点。改图干预另外计算。

[EleutherAI's scoring interface](https://github.com/EleutherAI/lm-evaluation-harness/blob/main/docs/model_guide.md) and [OpenCompass discussion 369](https://github.com/open-compass/opencompass/discussions/369) illustrate the distinction between context and scored continuation. We have not run their implementations here. The 68 prompts reuse known synthetic material. Pairs within prompts and placements within codes are dependent. These counts describe the observed exports and prompts. Evaluating a benchmark would require testing its own tokenizer, inference path and score mask.

两套开源评测工具的资料说明了上下文和待评分内容如何划分。这里没有运行它们。68 条提示沿用已见过的人工数据。各候选对共用一次提示，同一编码的两个位置也有关联。若要测某个真实榜单，还需按该榜单的分词、推理路径与计分掩码复核。

## Completing the precision control · 补齐全精度对照

[Follow-up plan / 追加方案](https://github.com/zaki-zzz/Veritas-Context-Lab/blob/d84cf1ae469ec92789a6719fbdaea13f8532ad9b/results/replay/cancel/FP-PLAN.md) · [64 new records / 新记录](precision.jsonl) · [Matched rows / 配对明细](precision.json)

After seeing the initial four FP32 controls and both complete quantized runs, we filled in rows 3 through 66 on the Qwen FP32 export. The tables above retain the original four. The explorer includes all 68 and marks the two groups. The extra 704 calls bring local inference to 3,684 passes. This adds coverage of a different export on the same prompts.

看完最初四条对照和两款量化结果后，按追加方案在 Qwen 全精度导出上补测了第 3 至 66 条。上面的表保留原定四条，交互图显示全部 68 条并标明分组。追加 704 次，本机合计推理 3,684 次。全部提示与量化组相同。

|FP32|N|Any reversal 有换序|Pairs 换序对|Top 首选变动|C varies 共同项变化|Digit varies 末位行变化|
|---|---:|---:|---:|---:|---:|---:|
|Additional 追加|64|0|0|0|0|0|
|Combined 合计|68|0|0|0|0|0|

Of the 68 prompts, a J to S reversal occurred on both Qwen exports for 0, on the quantized export alone for 48, on FP32 alone for 0 and on neither for 20. Changing exports can also change kernels and graph structure.

Qwen 两版都出现换序的提示有 0 条，仅量化版出现 48 条，仅全精度版出现 0 条，两版都没有 20 条。更换导出也可能改变计算图和底层算子。

## Independent Ubuntu replay · Ubuntu 独立复现

Devin ran an independent implementation in Ubuntu on the unedited SmolLM2 export from [the initial collector revision](https://github.com/zaki-zzz/Veritas-Context-Lab/tree/b79caca23838927c86704d7126ea38d33aed9c9a). The [reported environment, 68 rows and aggregate digest](ubuntu.json) match the Windows results on all 68 reversal counts, all 136 maximizing sets and the ordered digest for 680 blocks of thirteen full logit rows. The replay covers the ten original candidate passes per prompt. The host returned counts and a digest, not a second copy of the raw tensors.

Devin 在 Ubuntu 独立编写程序复跑 SmolLM2 原图的候选推理。68 个逐条换序数、136 个首选集合和 680 组输出的汇总摘要都与 Windows 一致。每组包含 13 行完整输出。云端回传逐条统计与汇总摘要，范围仅限原图的候选推理。前缀重算、改图和 Qwen 仍为本机实验。

Run the following to verify the follow-up and the Ubuntu report. The next two commands collect the extra controls and package them in the same scratch copy after the original runs below.

第一条核查新增对照和 Ubuntu 报告。后两条供重新采集使用，请先在同一独立副本中完成下方原实验。

~~~text
python -m veritas.cancel_extension
python -m veritas.cancel_run --qwen QWEN --smol SMOL --output RAW --name fp --extend-fp
python -m veritas.cancel_extension --collect RAW
~~~

## Recompute · 复算

[Qwen](qwen.jsonl) · [SmolLM2](smol.jsonl) · [Qwen FP32](fp.jsonl) · [Summary](summary.json) · [Collector](../../../veritas/cancel_run.py) · [Audit](../../../veritas/cancel_audit.py)

Run the first command from the project root with standard Python to rebuild every statistic from saved log probabilities. Stored binary64 values are summed as exact fractions for all ordering decisions. Probabilities came from a float64 log-softmax of float32 logits. The digests describe C-order float32 bytes. The ordered full digest hashes the concatenated ASCII hex digests for the thirteen rows per candidate in prompt order and ascending digit order, with no separators. Raw tensors are omitted.

在仓库根目录运行第一条命令即可用标准库复算统计。原始输出为单精度，用双精度算对数概率，再将保存的双精度数按其精确分数值相加比较。摘要取单精度数组按行排列的原始字节。整组摘要按提示编号和末位升序，将每个候选 13 行输出摘要的十六进制 ASCII 字符串无分隔拼接，再算 SHA-256。文件未包含原始张量。

For fresh inference use a scratch copy. Prepare QWEN and SMOL with the [pinned exports and tokenizer files](../../family/README.md) and include Qwen's [model.onnx](https://huggingface.co/onnx-community/Qwen2.5-0.5B-Instruct/tree/22942cb7d7ba4cc81bb4673549ca4d4614469b5e/onnx) in QWEN. Use an empty RAW directory. A full collection takes 2,980 calls including 140 prefix calls and 80 full-window checks. The last command writes new measurements into the scratch copy. The frozen verifier expects the recorded package versions.

如需重新推理，请使用独立副本，按链接准备两款固定模型和分词器，另将全精度 model.onnx 放入 QWEN。RAW 使用空目录。共 2,980 次前向，含 140 次前缀推理与 80 次全窗口对照。最后一条会在副本中写入新数据。复算器按记录的依赖版本核查。

~~~text
python -m veritas.cancel_audit
python -m pip install -r requirements-budget.txt onnx==1.24.0 protobuf==7.37.1
python -m veritas.scale_graph --model QWEN --out QWEN/scale_probe.onnx
python -m veritas.family_window --model SMOL --probe SMOL/probe128.onnx
python -m veritas.cancel_run --qwen QWEN --smol SMOL --output RAW --name qwen
python -m veritas.cancel_run --qwen QWEN --smol SMOL --output RAW --name smol
python -m veritas.cancel_run --qwen QWEN --smol SMOL --output RAW --name fp
python -m veritas.cancel_audit --collect RAW
~~~

AI assisted with design, code, experiments, review and writing. 设计、代码、实验、复核与写作均使用 AI 辅助。
