# What changes with one leading space? · 答案前加一个空格，会改变什么？

[Fresh replication · 新样本复测](../segment/README.md) · On 120 new prompts the original Qwen difference fell from +0.950 to −0.023 percentage points. 新样本中 Qwen 的原始差值从 +0.950 变为 −0.023 个百分点。

[Explore the 120 prompts](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/format/) · [中文交互图](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/format/?zh) · [Plan before inference / 推理前方案](https://github.com/zaki-zzz/Veritas-Context-Lab/blob/12034e4dd079c5cc4adc2e97f6fc3bd72b724849/results/replay/FORMAT-PLAN.md)

**Qwen's mean disagreement rose by 0.950 percentage points**, with a positive change after omitting any one seed. [Prompt 2](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/format/?row=2) gained disagreements after two and eleven characters. On SmolLM2 a single disagreement disappeared on [prompt 90](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/format/?row=90), after its first character. Removing seed 2003 leaves no change.

**Qwen 的平均分歧率上升 0.950 个百分点**，逐个移除任一种子仍然上升。[第 2 条](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/format/?zh&row=2)在两个字符和十一个字符后出现了新的分歧。SmolLM2 只在[第 90 条](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/format/?zh&row=90)给出第一个字符后少了一处分歧，去掉种子 2003 后差值为零。

We supply a correct prefix, then ask whether two ways of reading the same prompt produce different top choices for the next token. The first reads the whole prompt at once. The second reads its final token separately. Each path starts with an empty cache. Before replacing the model's preferred token with the next prescribed token, we record that preference, even if it would stop the answer.

给模型提供正确前缀，比较两种输入方式接下来最想选的 token。第一种一次读完整条提示，第二种单独读最后一个输入 token。每条轨迹用新缓存，逐步记录原预测，再喂入指定的正确 token。即使模型原本会停止，也记录该选择。

## Paired results · 配对结果

|Export 导出|Bare 原样|Space 空格|Change 变化 (pp)|Omit one seed 逐个剔除种子 (pp)|Fewer / same / more 减少、持平、增加|
|---|---:|---:|---:|---:|---:|
|Qwen2.5 0.5B|3.801%|4.751%|+0.950|+0.610 … +1.244|16 / 84 / 20|
|SmolLM2 360M|0.958%|0.839%|-0.119|-0.125 … +0.000|1 / 119 / 0|

For each prompt we divide the number of different predictions by its number of shared boundaries. We then average across 120 prompts. Change is space minus bare in percentage points. The range removes each of 20 seeds in turn, six prompts at a time. It measures sensitivity to seed selection. The 120 prompts contain 60 distinct answers repeated at two positions. They come from earlier experiments and cover widths 8, 10 and 12.

每条提示先算分歧位置占共同位置的比例，再对 120 条提示等权平均。变化量为加空格减原样，单位是百分点。每次移除一个种子的全部六条提示，范围用于观察结果对种子选择的敏感性。沿用早期实验的 120 条提示，60 个不同答案各出现于两个位置，宽度为 8、10、12。

## What is a shared boundary? · 哪些位置可以比较？

Encode the 12-character code plus LF on its own, with or without a leading ASCII space. Count only code characters. After 1 through 11 characters we keep a position if all four encodings end a token there. Each export has 1,060 such positions across the prompts. The target ID at the next step matched between spellings at every retained position within each export. Compare predictions only within a vocabulary.

将 12 字符答案与换行单独编码，分别采用原样和前置一个半角空格。只按已给出的答案字符数对齐。在第 1 到 11 个字符后，只有两个模型、两种格式都恰好结束一个 token 才保留。每个导出合计有 1,060 个共同位置，同一导出的两种格式在这些位置上的下一目标 ID 全部一致。不同词表之间只比较发生分歧的位置。

|Disagreements 分歧位置|Only bare 仅原样|Only space 仅空格|Both 两种都有|Neither 两种都无|
|---|---:|---:|---:|---:|
|Qwen2.5 0.5B|22|31|18|989|
|SmolLM2 360M|1|0|8|1051|

Both exports disagreed at the same location on 0 bare and 0 spaced positions. These counts pool positions. The primary table weights prompts equally.

两个导出同时出现分歧的位置，原样有 0 处，加空格有 0 处。这里合并位置计数，主表则按提示等权。

## Exploratory checks · 补充分析

|Export 导出|Form 格式|Both correct 同对|Same wrong 同错|One correct 一对|Different wrong 异错|
|---|---|---:|---:|---:|---:|
|Qwen2.5 0.5B|Bare 原样|955|65|28|12|
|Qwen2.5 0.5B|Space 空格|946|65|36|13|
|SmolLM2 360M|Bare 原样|1045|6|8|1|
|SmolLM2 360M|Space 空格|1046|6|7|1|

The first two columns of counts are agreements. A common wrong choice also counts as agreement. These are next-token comparisons with the answer supplied up to that point. The experiment gives no new free-generation accuracy scores.

前两列计数都属于一致，其中包括选择了同一个错误 token。这里只测已知正确前缀时下一步选什么。完整答案由实验程序提供，不能计入自然回答的正确次数。

|Change 变化 (pp)|74 digit starts 首位数字|46 letter starts 首位字母|
|---|---:|---:|
|Qwen2.5 0.5B|+0.158|+2.224|
|SmolLM2 360M|-0.193|+0.000|

Both tokenizers kept an isolated space followed by the original IDs for every digit start. Every letter start changed the encoding. Group membership coincides with the first character type. A difference between these groups cannot isolate tokenization. Adding a space can change the cache and position indices as well. These two tables were added during collection. The primary analysis follows the linked plan.

两个分词器在所有数字开头样本上都把空格单独编码，并保留原答案 ID。所有字母开头样本都发生重新分词。分组与首字符类型完全重合，无法从组间差异中单独识别分词作用。前导空格也可能影响缓存和位置编号。补充分析在采集期间加入，主分析按上方方案执行。

## Windows and Ubuntu · 跨主机复跑

All 120 SmolLM2 rows matched the [Ubuntu report](ubuntu.json), both as one SHA-256 digest and in ten consecutive groups of 12. The 480 paths include 5,548 greedy choices. The records cover target IDs, token pieces, predictions and cache lengths. They do not include the full score vectors or cache contents.

Windows 本机和 Ubuntu 复跑的 SmolLM2 全部 120 行，整表与连续每 12 行的十组摘要均相同。480 条轨迹有 5,548 次预测。比较字段包括目标 ID、分词、贪心选择和缓存长度，未记录全量分数或缓存张量。

Devin ran the [collector](https://github.com/zaki-zzz/Veritas-Context-Lab/tree/5f7f090cf78c3f2a6d8cf78cac1144972ead93cb) on Ubuntu 22.04.5, Intel Xeon, Python 3.13.18. The first 12 rows used a loop limited to those prompts after the full preflight. The unmodified collector reused those rows, reached 107 before its time limit, then resumed to 120. The Windows host used an i9-13900H and Python 3.13.7. Both used the pinned packages. The exported rows here are from Windows. The Ubuntu digests were returned separately. The earlier 12-row pilot had a transcription error in one displayed short hash, corrected against the checkpoint before the final comparison.

Ubuntu 22.04.5 在 Intel Xeon 和 Python 3.13.18 上由 Devin 执行。前 12 行先做全量输入核对，再限制循环长度。随后原程序保留这些记录，达到时限时已存 107 行，重新启动后补齐。Windows 使用 i9-13900H 与 Python 3.13.7。依赖版本一致。公开逐条记录来自 Windows，Ubuntu 返回摘要。首次报告中第 009 行的短摘要曾误抄，经原文件核对后已更正。

Hash sorted-key compact ASCII JSON with one LF per row, in collector order. Run **python -m veritas.format_host** to compare the Windows export with the Ubuntu report. Use **python -m veritas.format_host --raw RAW/smol** to check another set of numbered records. The report verifies recorded agreement. A fresh independent run still needs the model.

按采集顺序，每行使用键名排序的紧凑 ASCII JSON 加一个换行。以上两条命令分别比较已发布的数据和其他主机的原始文件。独立重跑仍需模型文件。

## Reproduce · 复算

[Qwen](qwen.jsonl) · [SmolLM2](smol.jsonl) · [Summary / 汇总](summary.json) · [Position lists / 位置明细](positions.json) · [Collector / 采集](../../../veritas/format_run.py) · [Verifier / 核验](../../../veritas/format_audit.py)

From the repository root, the first two commands use only the Python standard library. The remaining commands rerun inference with the [pinned files and CPU environment](../../family/README.md). Use a scratch checkout because the export and viewer generator write result files. RAW must be separate from the published files.

仓库根目录下，前两条命令只需 Python 标准库。后三条需要[固定权重和 CPU 环境](../../family/README.md)，请替换目录名并使用仓库副本。导出和交互图生成会写入结果目录，RAW 请与公开结果分开存放。

~~~sh
python -m veritas.format_audit
python verify_results.py
python -m veritas.format_run --qwen QWEN --smol SMOL --out RAW
python -m veritas.format_audit --source RAW --qwen QWEN --smol SMOL
python -m veritas.format_view
~~~

Across both exports the 960 forced paths contain 10,988 choices. Offline checks rebuild the comparison, check the cache length at every step and compare the natural choices until the forced path departs from the recorded natural run. Confirming subsequent choices requires inference. AI assisted with design, review, software, execution and writing.

两个导出共 960 条强制轨迹，记录 10,988 次选择。离线复核会重算比较、检查每一步缓存长度，并对照历史自然输出直到首次替换。核验替换后的真实选择需要重新推理。设计、审阅、软件、执行及写作使用 AI 辅助。
