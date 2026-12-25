# Can later tokens change an earlier prediction? / 后文能改变前面的预测吗？

**Yes, on this quantized CPU model.** Replace the last 16 tokens of a 246-token input and the score vector at position 229 changes on **120 of 120** prompts. Estimate the dynamic quantization parameters from positions 0–229 and that count falls to **0 of 120**. All 246 tokens still pass through the network. Only **3 of 120** replacements changed the most likely token under the full window.

**在这份量化 CPU 模型上，可以。** 输入 246 个 token，替换最后 16 个，观察第 230 个位置的预测。120 条输入的分数向量全部改变，其中 **3 条**的首选 token 改变。把动态量化的统计范围缩到前 230 个位置后，仍然计算整段输入，120 条的分数向量都不再随后缀变化。

[Main observations / 逐条观测](observations.jsonl) · [Controls / 对照](controls.jsonl) · [Summary / 汇总](summary.json) · [Environment / 环境](setup.json) · [Code / 复算](../../veritas/scale_audit.py)

## Two windows, one graph / 同一张图，两个统计窗口

We changed the range calculation at all 96 [DynamicQuantizeLinear](https://onnx.ai/onnx/operators/onnx__DynamicQuantizeLinear.html) sites in one ONNX export of Qwen2.5-0.5B-Instruct. A slice along the sequence axis supplies a scalar scale and zero point. [QuantizeLinear](https://onnx.ai/onnx/operators/onnx__QuantizeLinear.html) applies those parameters to the entire activation tensor. The graph accepts a runtime bound of 246 or 230. Weight initializers, absolute positions, masks, batch size one and the output index stay fixed.

We compared the original export to the edited graph with the bound set to 246. All **480** vectors matched exactly at the inspected position, including the three edits or repeats per prompt. The runner alternates arm order within each stratum. The first 12 cases by stratum are the previously published [suffix subset](../boundary/q-suffix.jsonl) at every tenth shuffled index. Their original measurements matched. The other 108 had appeared in earlier tasks and are new to this suffix experiment.

在同一份模型中，96 处动态量化操作先按序列维截取统计窗口，得到尺度和零点，再量化完整张量。设为 246 时，改图与原图在目标位置的 480 对向量逐项相等。两组内分别交替执行顺序。按打乱后的顺序每十条抽一条，共 12 条用于对齐上轮后缀实验，原图复测结果一致。其余 108 条此前参与过其他任务，本轮首次用于后缀实验。

F uses 246 positions and P uses 230. Δ counts nonzero maximum absolute score differences within each arm. Top counts changes in the most likely token. The last column gives the median maximum absolute score difference for F. Indices start at zero. Reverse positions 230–245 or overwrite them with a copy of positions 100–115.

F 用全部 246 个位置估计参数，P 只用前 230 个。Δ 列统计同一条件下最大绝对分差大于零的输入数，Top 列统计首选改变数，最后一列是 F 的最大绝对分差中位数。位置从 0 开始。两种编辑分别把位置 230–245 逆序，或替换成位置 100–115 的内容。

| Edit / 编辑 | N | Δ F | Δ P | Top F | Top P | Median F |
|---|---:|---:|---:|---:|---:|---:|
| Calibration 校准 · Repeat 重复 | 12 | 0 | 0 | 0 | 0 | 0.000 |
| Calibration 校准 · Reverse 逆序 | 12 | 12 | 0 | 0 | 0 | 3.852 |
| Calibration 校准 · Replace 替换 | 12 | 12 | 0 | 1 | 0 | 4.196 |
| Extension 扩展 · Repeat 重复 | 108 | 0 | 0 | 0 | 0 | 0.000 |
| Extension 扩展 · Reverse 逆序 | 108 | 108 | 0 | 3 | 0 | 3.583 |
| Extension 扩展 · Replace 替换 | 108 | 108 | 0 | 2 | 0 | 3.928 |
| All 合计 · Repeat 重复 | 120 | 0 | 0 | 0 | 0 | 0.000 |
| All 合计 · Reverse 逆序 | 120 | 120 | 0 | 3 | 0 | 3.583 |
| All 合计 · Replace 替换 | 120 | 120 | 0 | 3 | 0 | 3.931 |
| Constant 固定后缀 | 12 | 12 | 0 | 0 | 0 | 3.376 |
| At 229 改当前位置 | 12 | 12 | 12 | 11 | 11 | 11.325 |

The last two rows are **follow-up controls** chosen after calibration on the same 12 cases. Constant fills positions 230–245 with token ID 0. Inside changes only the current token at 229 to ID 0 (or 1 if already 0). Both windows still respond to the current token. All 36 follow-up comparisons between the original and the full window agree.

最后两行是校准后追加的 12 条对照。一项把最后 16 个位置统一设为 ID 0，一项只改当前位置 229，原值为 0 时改成 1，否则改成 0。两种窗口仍会响应当前位置的改变。原图与全窗口改图的 36 对复测也全部一致。

## What changed on the untouched inputs? / 原始输入受到什么影响？

Switching the window alone changed **120/120** original score vectors and **2/120** top choices. The shorter window can clip later activations. The experiment identifies a route through which the suffix affected an earlier score in these full passes. It does not measure generation quality, isolate a single layer, or explain how many of the [13 split-prefill score flips](../boundary/README.md) came from this mechanism.

仅改变统计范围，原始输入中有 **120/120** 条的分数向量和 **2/120** 条的首选发生变化。短窗口可能使后续位置的激活值超出量化范围。实验定位了完整前向计算中后文影响前面分数的一条路径。生成质量、单层贡献，以及分段输入导致的 13 次正误变化中有几次来自这条路径，都还需要单独测量。

## Prior work / 已有工作

[ONNX Runtime issue 10111](https://github.com/microsoft/onnxruntime/issues/10111) and [Quantamination](https://arxiv.org/abs/2604.26505) examine effects across examples. [MatX](https://matx.com/research/leaky_quantization) discusses future information in block-quantized attention. Here we directly change the statistics window in a batch-one ONNX graph and compare vectors both before and after each edit.

已有工作讨论不同样本共享量化参数，以及分块量化注意力中的后文影响。本次在单条输入的 ONNX 图里直接改变统计窗口，同时测量改写本身的影响和每种编辑的影响。

## Reproduce / 复现

Run the first two commands from the repository root for an offline audit. For inference use two Python 3.13 environments. Prepare MODEL with the [pinned files](../budget/README.md#repeat-inference). In the graph environment install onnx 1.24.0 and protobuf 7.37.1. Build a new graph file outside the repository. Switch to the [inference environment](../../requirements-budget.txt) for the remaining commands. Use fresh paths. The graph hash is checked before inference.

前两条命令用标准库离线复算。重新推理需按上轮说明准备模型文件。用两个 Python 3.13 环境分别生成图和执行推理，路径均选仓库外的新位置。先运行 12 条校准，再运行 108 条扩展和追加对照。不同设备或依赖版本可能改变结果。

~~~sh
python -m veritas.scale_audit
python verify_results.py

# Graph environment / 构图环境
python -m pip install onnx==1.24.0 protobuf==7.37.1
python -m veritas.scale_graph --model MODEL --out PROBE.onnx

# Inference environment / 推理环境
python -m pip install -r requirements-budget.txt
python -m veritas.scale_probe --model MODEL --probe PROBE.onnx --out RAW --phase calibration
python -m veritas.scale_probe --model MODEL --probe PROBE.onnx --out RAW --phase extension
python -m veritas.scale_control --model MODEL --probe PROBE.onnx --out RAW/controls.jsonl
python -m veritas.scale_audit --raw RAW --out EXPORT
~~~

AI assisted with design, software, execution, analysis and writing. 实验设计、开发、运行、分析与写作使用 AI 辅助。
