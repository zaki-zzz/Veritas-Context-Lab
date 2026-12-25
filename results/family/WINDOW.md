# Does the end of a prompt affect an earlier prediction?
# 提示末尾的内容会影响前面的预测吗？

[Individual measurements / 逐条结果](window.jsonl) · [Summary / 汇总](window-summary.json) · [Graph changes / 改图](../../veritas/scale_graph.py) · [Earlier Qwen experiment / 前次 Qwen 实验](../scale/README.md)

**SmolLM2, CPU, batch size one.** Replacing the last 16 input IDs changed the earlier score vector on all 120 prompts, including 10 changes to the highest-scoring token. When the quantizers estimated their parameters using only the prefix, all 120 pairs gave identical vectors.

**SmolLM2，CPU，批量为一。** 替换最后 16 个输入 ID 后，之前一个位置的预测分数在 120 条提示上全部变化，其中 10 条的首选 token 改变。只用前缀估计量化参数时，120 对的预测分数都一致。

|Comparison / 对照|Changed score vectors / 分数向量改变|Changed top choices / 首选改变|
|---|---:|---:|
|Original export, replace suffix / 原图改后缀|120/120|10/120|
|Edited graph, full statistics, replace suffix / 改图全窗口改后缀|120/120|10/120|
|Edited graph, prefix statistics, replace suffix / 改图前缀窗口改后缀|0/120|0/120|
|Original vs edited full window, both inputs / 两种输入分别核对原图和改图全窗口|0/240|0/240|
|Original text, change window only / 原文不变只改窗口|120/120|10/120|

## What changed

Take each of the [120 matched inputs](README.md), length N between 258 and 264 IDs. Keep positions 0 through N−17 fixed. Copy the first 16 IDs over the final 16. Compare all 49,152 next-token scores at position N−17 before and after this replacement. Each forward pass starts with an empty cache. We alternate the order of the three settings by prompt. The score difference is the maximum absolute component difference. A zero means exact numerical equality on this run.

Each of the 128 dynamic quantizers sees a rank-three activation. The edited graph derives a scale and zero point from a slice containing either N or N−16 positions, then quantizes the entire activation. Initializer bytes stay unchanged. The edited full-window control agreed with the original on all 240 vectors. The two sets of ten top-token changes overlap on just five inputs. The final row measures how often the intervention changes the prediction on the original text. We measured neither an improvement in answer quality nor the cause of the 24 final score flips in the separate generation study.

This exploratory follow-up reuses all texts and adds 720 forward passes. It extends the earlier Qwen comparison to a second export. Related work includes [prefix invariance](https://arxiv.org/abs/2608.22876), [MatX](https://matx.com/research/leaky_quantization) and [Sarvam](https://www.sarvam.ai/blogs/causal-mxfp8-attention).

## 改动与解释

沿用同文实验的 120 条提示，长度 N 为 258 至 264 个 ID。用开头 16 个 ID 覆盖末尾 16 个，保持前 N−16 个位置不变。在前缀末位也就是从零计数的 N−17 处，逐项比较预测下一个 token 的 49,152 个分数。每次前向计算清空缓存，三种设置按提示交替正序、逆序。差值取所有分量绝对差的最大值。

在 128 处动态量化节点，先从全长或前 N−16 个位置估计比例与零点，再对完整张量量化。所有初始化参数逐字节保持不变。改图全窗口的 240 个向量均与原图相同。最后一行说明仅换统计范围也会改变原文的预测。两组首选变化各有 10 条，其中仅 5 条重合。这个探索性实验复用原有提示，另计 720 次前向计算。它没有测量最终回答质量，也无法单独解释生成实验中的 24 次翻转。

## Reproduce / 复现

Use the [pinned files and runtime](README.md) for SMOL and QWEN. Use a separate graph environment with ONNX 1.24.0 and protobuf 7.37.1 for the second command. The original export includes an ONNX Runtime operator outside the standard opset. The script checks each inserted node against opset 14 and checks the edited file digest. ONNX Runtime loads the whole graph. Use new output paths.

按同文实验准备两个模型目录。第一条命令离线复算，第二条在独立的改图环境中运行，第三条切回推理环境。原图含标准算子集以外的运行时算子，脚本按 opset 14 检查新增节点，核对成品文件摘要，由 ONNX Runtime 加载整图。使用新输出路径。

~~~sh
python -m veritas.window_audit
python -m veritas.family_window --model SMOL --probe PROBE.onnx
python -m veritas.family_window --model SMOL --probe PROBE.onnx --qwen QWEN --out REPEAT.jsonl
~~~

AI-assisted experiment, analysis and documentation / 实验、分析与文档使用 AI 辅助。
