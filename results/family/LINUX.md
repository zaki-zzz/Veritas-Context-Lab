# Repeating the SmolLM2 run on Linux · Linux 同文复跑

[Input protocol and outputs](https://github.com/zaki-zzz/Veritas-Context-Lab/tree/4f13c37014e023bcd7cd7df96ce1b1e7903bae89/results/family) · [Comparator / 比对程序](../../veritas/host_compare.py)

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
