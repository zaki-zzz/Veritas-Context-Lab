# Repeating the SmolLM2 run on Linux · Linux 同文复跑

[Input protocol and outputs](https://github.com/zaki-zzz/Veritas-Context-Lab/tree/4f13c37014e023bcd7cd7df96ce1b1e7903bae89/results/family) · [Comparator / 比对程序](../../veritas/host_compare.py)

## Full generated IDs · 完整生成序列

**2,738 IDs across 240 outputs.** The Windows and Ubuntu runs produced the same digest over all 240 ordered records. This second comparison includes the tokens after divergence. We read the original saved cases on each machine. No additional generations were needed. The Linux digest was computed by Devin in the earlier Ubuntu workspace. The [published ID list](ids.json) was built from the Windows files. This checks generated IDs only. The runs did not record full logits or cache tensors.

**240 条输出，合计 2,738 个 ID。** 两台机器从各自留存的原始记录独立计算，完整序列摘要一致，包括首次分歧之后的部分。Devin 在原 Ubuntu 工作区核对，公开 ID 来自 Windows。复核沿用上次生成结果，未增加推理次数。此次比对范围为生成 ID，全量分数和缓存张量没有保存。

Each record contains the input ID digest, first chunk length and generated IDs including any stop. Sort the records lexicographically, serialize with Python JSON compact separators and hash the ASCII bytes without a trailing newline. 每条记录依次包含输入 ID 摘要、首段长度与含停止步的输出 ID。按上述顺序排序，用紧凑 JSON 序列化，载荷末尾无换行。

~~~python
rows = sorted([[r["sha"], r["first"], r["token_ids"]] for r in cases])
payload = json.dumps(rows, separators=(",", ":")).encode("ascii")
print(hashlib.sha256(payload).hexdigest())
~~~

~~~text
ff1065fddd0109bcc5ff023d7d12cd8f61ea55116679512842328d0eb387065a
~~~

Run the first command for the published reference or the second with all 240 raw case files from your run. It reports the first differing ID position in each mismatched output, starting at one. 第一条复算公开数据。第二条读取本地 240 个原始文件，报告每条不同输出首个分歧位置，从一开始计数。

~~~sh
python -m veritas.host_tokens
python -m veritas.host_tokens PATH_TO_RAW_CASES
~~~

## Earlier comparison of summary fields · 首次导出字段对照

A second CPU environment regenerated all 240 responses. **120 of 120 exported rows agreed** after matching by input ID digest. That includes every correctness label, stopping flag, generated length, common prefix length and first differing step. These summaries cannot establish token-for-token identity after divergence.

|Environment / 环境|Windows|Ubuntu 22.04.5|
|---|---|---|
|Processor / 处理器|Core i9-13900H|Intel Xeon VM, 2 logical CPUs|
|Full / 整段答对|47|47|
|Split / 分段答对|45|45|
|Flips / 正误翻转|24|24|
|Before either stop / 两路均未停时已分歧|12|12|

The Linux run used Devin with the pinned public model files, ONNX Runtime 1.32.0, NumPy 2.5.5 and tokenizers 1.0.1. The first 41 pairs were exported when the first session reached its time limit. After verifying the checkpoints the collector resumed at case 83 (one-based). The final export contained the original 41 pairs unchanged. This repeats the same implementation and prompts on another host. Count the 240 repeated generations separately from the primary runs.

Linux 使用 Devin 在另一台主机上从模型重新生成全部 240 条输出。第一次运行达到时限，保留前 41 对，核实检查点后从第 83 次生成继续。最终文件的前 41 对与首轮记录相同。逐个匹配输入摘要后，120 对全部导出字段一致，包括正误、停止标记、生成长度、共同前缀长度和首次分歧步。摘要不包含原始生成 ID，分歧后的每个 ID 是否相同无法据此判断。复跑沿用同一套代码和提示，次数单列。

The normalized Linux rows serialize to the same [pairs.json](pairs.json) bytes as the first export. One copy is stored. SHA-256 of the pretty-printed array with two-space indentation, LF line endings and a final newline / 两份记录统一为两空格缩进、LF 换行且末尾保留换行后完全相同，仅保存一份。文件摘要如下。

~~~text
da58908716004894a2b27b77b885fd4bc45b1237dbb005c02f6bda8056aae739
~~~

To check your own run, generate a new export following the linked protocol. Pass the independent output file below. Partial subsets are supported. Missing inputs are reported separately. 按实验说明导出新数据，再传入新文件路径。可以只核对部分输入，程序会报告遗漏数量。

~~~sh
python -m veritas.host_compare EXPORT/pairs.json
~~~

AI assisted with the two runs, comparisons and reporting. 两次运行、复算和写作均使用 AI 辅助。
