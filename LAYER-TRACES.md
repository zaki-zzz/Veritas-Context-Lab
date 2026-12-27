# Can the same batch realize every maximum? · 同一批次能否同时给出各层最大值？

[Trace row R02 across 462 batches](https://zaki-zzz.github.io/Veritas-Context-Lab/stability/?lang=en&view=layers&row=2&batch=6) · [查看 R02 的 462 个可行批次](https://zaki-zzz.github.io/Veritas-Context-Lab/stability/?lang=zh&view=layers&row=2&batch=6)

Three rows A=(1,0), B=(0,4), C=(5,0) enter a shared unsigned 8-bit quantizer. The first projection keeps only the second coordinate. The next layer reads that output. A batch of two containing A can have first-layer maximum 5 or second-layer maximum 4. It cannot have both. The first needs C and the second needs B. Add D=(5,4) and A,D realizes both. A tie can save a slot.

三行 A=(1,0)、B=(0,4)、C=(5,0) 共用无符号 8 位量化尺度。第一层投影只取第二个坐标。固定 A 且每批两行，第一层取到最大值 5 需要 C，第二层取到 4 需要 B。两个条件分别可达，一起却不可达。再加 D=(5,4)，A 与 D 就能同时满足。并列极值会改变最少所需行数。

~~~sh
python reproduce.py
python -m unittest tests.test_layer_traces
python -c "from veritas.layer_traces import traces; print(traces([[1,0],[0,4],[5,0]], [[[0,1]],[[1]]], 2, 0))"
~~~

Python 3.10+ with its standard library. The example returns traces (4,4) and (5,0). Each value includes the final target sum and one zero-based batch witness. No model or dataset download.

用 Python 3.10 以上标准库即可复算。示例返回 (4,4) 与 (5,0)，每项附目标行最终坐标和与一组从零编号的见证。无需另下载模型或数据。

## Model and proof · 模型与证明

For each layer, M is the largest input coordinate in the selected rows. For M>0 replace x by (M/255) roundEven(255x/M). At M=0 all inputs remain zero. Apply a signed integer matrix independently to each row and clip negative outputs to zero. No biases. All inputs start as nonnegative integers. The score is the final row sum. Distinct row IDs are sampled without replacement, even if their values are identical. This is an ideal rational model of one special case of [dynamic quantization](https://onnx.ai/onnx/operators/onnx__DynamicQuantizeLinear.html).

每层取选中行的最大坐标 M。M 非零时按 M/255 为步长就近舍入，正中间取偶数。全零时保持为零。各行分别乘同一整数矩阵并将负值截为零。输入为非负整数，不加偏置。编号不同的相同行可同时入选，每个编号最多一次。

1. **Condition on a prefix of proposed maxima.** Each remaining row has a deterministic activation under that prefix. Remove rows exceeding any proposed maximum. Set bit j on a row when it attains maximum j. After each new layer recompute feasibility on the surviving rows, keeping their earlier bits.
2. **Force the target into the batch.** For each union of bits keep one smallest set of rows containing the target with exactly that union. Start with the target. When scanning another row, either skip it or add it to each existing state. Future rows can extend a smaller representative at least as well as a larger one because their IDs are disjoint from every processed prefix. Never reuse a previous layer's chosen witness as a mandatory subset.
3. **Exactness.** Every feasible batch covers all bits. Conversely, if all bits can be covered in at most B slots and at least B rows survive, fill unused slots with arbitrary eligible rows. All selected coordinates are bounded by the proposed maxima and each maximum is attained. Induction over layers then recovers the exact trace and score. Enumerate each distinct surviving row peak at the next step. Every real batch supplies such a peak, so no trace is lost.

先假定一段最大值序列。超界行被排除，其余行记录自己在哪些层取到最大值。固定目标行，对每种已覆盖层的集合，保留包含目标且使用行数最少的一组。每处理一行，分别尝试选与不选。后续行与处理过的编号不交，因此同覆盖集合下更小的代表不吃亏。每层重新检验全部可用行，允许更换之前的见证。若存活行至少 B 个且覆盖全部层最多用 B 个，任意补齐到 B 行即可。各层都有行取到上界，也没有行超界，逐层归纳即得精确性。每个真实批次下一层的最大值必然来自存活行，因此枚举这些分支不会漏解。

With N rows and L layers there can be N to the power L sequences. The cover step has at most 2 to the power L states and scans at most N rows for each proposed prefix. Copying witnesses, matrix arithmetic and integer bit lengths cost extra. The implementation caps L at four. Subset enumeration can cost less, especially for small B.

最坏有 N 的 L 次方种极值序列。每个候选前缀要检查最多 N 行，覆盖状态最多 2 的 L 次方。见证复制、矩阵计算和整数位长另计。示例限四层以内，小批量直接枚举可能更快。

## Exhaustive check · 全量对照

The [12-row synthetic fixture](evidence/layer-inputs.json) includes duplicates, zeros and three projections. [The independent oracle](proof_case.py) runs every subset with Fraction and built-in rounding. [The implementation](veritas/layer_traces.py) carries integer numerators, uses quotient and remainder for ties, and multiplies a common denominator by 255 per layer. The replay checks every reachable sequence and every returned witness. It hashes all sorted target, trace and score records per batch size.

固定合成输入含重复行、零行和三层投影。独立程序逐批用有理数前向计算。待测程序用整数商余实现舍入，分母逐层乘 255。复算时逐项核验序列、目标得分和见证，并对排序后的结果计算摘要。

| B | Subsets / 子集 | Target × subset / 目标与子集 | Target × trace / 目标与序列 | Targets with varying scores / 得分变化的目标 |
|---:|---:|---:|---:|---:|
| 1 | 12 | 12 | 12 | 0 |
| 2 | 66 | 132 | 87 | 11 |
| 3 | 220 | 660 | 181 | 11 |
| 6 | 924 | 5,544 | 156 | 11 |
| 8 | 495 | 3,960 | 123 | 11 |
| 12 | 1 | 12 | 12 | 0 |

Counts measure equivalent target contexts only. There is no timing result, no claim of fewer runtime calls and no joint scheduling guarantee for several targets. Per-target maxima may require mutually incompatible batches. The experiment excludes floating-point kernels, changing sequence shapes, padding, cross-row operations beyond shared maxima and whole-model Qwen inference.

计数反映目标行在各批次中的等价情形。未实测加速，也未证明减少真实模型调用。各目标的极端情形不一定能同时发生。模型不含浮点内核、可变形状、填充、其他跨行运算或完整 Qwen 网络。

## Related work checked 2026-12-27 · 查重范围

[QA-IBP](https://arxiv.org/abs/2211.16187) addresses adversarial robustness of quantized networks. [QEBVerif](https://arxiv.org/abs/2212.02781) bounds quantization error relative to a full-precision network. This check varies finite-pool batch membership at fixed arithmetic, with attainable maxima as the output. The set-cover recurrence is standard. The comparison covers the stated problems in these abstracts. Priority remains open.

前者研究量化网络对抗鲁棒性，后者比较量化网络与全精度网络的误差界。本例固定算术，只变动有限候选池的批次成员，输出可同时达到的最大值序列。覆盖集合的动态规划是常规方法。以上对照限于摘要明确描述的任务，原创性尚待核实。
