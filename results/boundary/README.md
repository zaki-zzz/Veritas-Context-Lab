# When do two answers diverge? · 答案从第几步开始不同？

[Interactive replay](https://zaki-zzz.github.io/Veritas-Context-Lab/results/boundary/) · [中文交互图](https://zaki-zzz.github.io/Veritas-Context-Lab/results/boundary/?zh) · [Summary / 汇总](summary.json) · [Earlier completions / 原始配对](../prefill/pairs.json)

A first-token check missed **12 of 13 changes in exact-answer correctness**. In 11 of those 12 pairs both outputs began with a space, token ID 220. A check through step 14 caught all 13 changes on these prompts and also flagged 61 pairs whose correctness stayed the same.

只比较第一个 token 会漏掉 **13 次正误翻转中的 12 次**。其中 11 对都以一个空格开头，ID 是 220。比较到第 14 步时，样本中的 13 次翻转全部被发现，同时也有 61 对正误未变却触发了警报。

## Replay a shorter check · 缩短检查窗口

Compare generated token IDs from the earlier 246 versus 245 + 1 experiment. Flag a pair if its first difference occurs by step N, including a difference in when generation ends. Score a flip only when one of the two stripped first lines exactly matches the target.

回放之前一次输入 246 个 token 和分两次输入 245 + 1 的生成序列。前 N 步出现 ID 差异或其中一方提前结束就触发警报。只有一方首行去掉首尾空白后精确命中，才算正误翻转。

| Steps / 步数 | Flagged / 警报 | Flips found / 发现翻转 | Missed / 漏掉 | Same score flagged / 同分报警 |
|---:|---:|---:|---:|---:|
| 1 | 20 | 1 | 12 | 19 |
| 4 | 39 | 5 | 8 | 34 |
| 8 | 49 | 7 | 6 | 42 |
| 12 | 65 | 12 | 1 | 53 |
| 14 | 74 | 13 | 0 | 61 |
| 32 | 77 | 13 | 0 | 64 |

The slider is a retrospective comparison. Fourteen is the last observed first difference among flipped pairs in this sample. Choosing a deployment threshold would require held-out prompts.

滑块展示已完成的实验。14 是本批翻转样本中最晚发生首次分歧的位置。要据此设置线上阈值，还需要独立样本。

## Move the split · 移动切分点

Hold the 246 IDs constant and compute only the next greedy token. Each cell counts first-token changes versus a fresh full pass of the same artifact. Each column reuses the same 120 inputs. For every tenth shuffled input, repeat the full pass and compare all logits.

固定 246 个输入 ID，仅观察下一次贪心选择。每格统计相对于该模型一次完整输入时，首选 token 出现变化的提示数。各列共用 120 条输入。按打乱后的顺序每十条额外完整运行一次，比较整组预测分数。

| Artifact / 文件 | CPU threads / 线程 | 245 + 1 | 244 + 2 | 230 + 16 | Repeat / 原样重复 |
|---|---:|---:|---:|---:|---:|
| [Quantized / 量化](q-5.jsonl) | 5 | 20 | 30 | 44 | 0/12 |
| [Quantized / 量化](q-1.jsonl) | 1 | 20 | 30 | 44 | 0/12 |
| [Full precision / 全精度](fp-5.jsonl) | 5 | 0 | 0 | 0 | 0/12 |

All four selected IDs per prompt agreed across one and five threads for all 120 prompts. The five-thread quantized 245 + 1 condition reproduced the earlier first-token choices for all 120 pairs. Across the three split positions, 50 distinct prompts changed at least once and 13 changed every time. For the full-precision export the maximum absolute logit difference at 245 + 1 was 0.00003433. The other two splits matched exactly.

量化版单线程和五线程每条提示的四个首选 ID 全部一致。量化版五线程的 245 + 1 对照逐条复现了旧实验中 120 对首选 token。三个切分位置合计有 50 条提示至少改变一次，13 条每次都变。全精度版本在 245 + 1 时最大绝对分数差约为 0.00003433，另两种切分的分数完全一致。

## Hold shape constant · 固定输入形状

Select shuffled indices 0, 10, …, 110. Keep the first 230 IDs and the input shape unchanged. Read the vector at zero-based position 229, before the edited suffix. Reverse the final 16 tokens or replace them with positions 100 through 115. For each condition report pairs with any nonzero logit difference, then pairs with a changed top choice. The control repeats the original complete array.

选择打乱后的第 0、10 到 110 号，每隔十条取一条。固定前 230 个 token 和总长度，读取第 230 个位置的预测。末尾 16 个 token 分别保持原样、倒序，或用从零开始编号的第 100 至 115 个 token 替换。每格依次列出分数有变化的对数、首选 token 有变化的对数，每组共 12 对。

| Artifact / 文件 | Repeat / 重复 | Reverse / 倒序 | Replace / 替换 |
|---|---:|---:|---:|
| [Quantized / 量化](q-suffix.jsonl) | 0, 0 | 12, 0 | 12, 1 |
| [Full precision / 全精度](fp-suffix.jsonl) | 0, 0 | 0, 0 | 0, 0 |

Each comparison stores the largest absolute logit difference, the reference top-two margin and both selected IDs. For a flip the reference margin cannot exceed twice that maximum difference. The audit also checks the shared baseline, prompt order, repeat placement and chart data.

每条记录保存最大绝对分数差、基准前两名分数差及双方选中的 ID。首选改变时，基准前两名之差至多为最大绝对变化量的两倍。审计还核对同一行是否共用基准、输入顺序、重复位置和图表数据。

## Context · 与已有工作的关系

[Cache-dependent divergence](https://arxiv.org/abs/2609.04748), [numerical variability](https://arxiv.org/abs/2506.09501) and [suffix effects in block quantization](https://matx.com/research/leaky_quantization) have precedents. This study joins prefix-length alerts to exact correctness on the same prompts and tests fixed-shape suffix edits on two CPU exports.

前缀复用、数值变化和量化下的后缀影响已有相关先例。这里用同一组提示，把比较窗口与最终正误逐条关联，再比较两份 CPU 模型在固定输入形状时对后缀改动的反应。

The quantized graph contains 96 [DynamicQuantizeLinear](https://onnx.ai/onnx/operators/onnx__DynamicQuantizeLinear.html) nodes. A scale computed over a shared tensor can depend on the suffix. The two files also differ in weights and operations. Isolating a cause requires changing one of those factors at a time.

量化图包含 96 个 DynamicQuantizeLinear 节点。共享张量上计算的量化尺度可能受后缀影响。两个模型文件的权重表示和运算路径也存在差异，确定具体原因需要逐个因素干预。

## Reproduce · 复现

From the repository root, run the offline audit with Python 3.10+ and its standard library. 在仓库根目录运行以下命令即可离线核对公开数据。

~~~sh
python -m veritas.boundary_audit
python -m unittest tests.test_boundary_probe
python verify_results.py
~~~

For new inference, follow [the prior environment instructions](../budget/README.md#repeat-inference), then add [onnx/model.onnx](https://huggingface.co/onnx-community/Qwen2.5-0.5B-Instruct/tree/22942cb7d7ba4cc81bb4673549ca4d4614469b5e/onnx) to MODEL as model.onnx. The [runner](../../veritas/boundary_probe.py) checks artifact digests. Use new output paths. Repeat for q-1, fp-5, q-suffix and fp-suffix. Omit --limit for the full grid. Run each separately to limit memory use.

重新推理请沿用上轮环境，额外把同一版本的全精度文件放到 MODEL 目录。输出路径须为新文件。依次换用上面列出的其他模式。去掉 --limit 可跑完整组。不同硬件和版本可能产生不同结果。

~~~sh
python -m veritas.boundary_probe --model MODEL --mode q-5 --out local.jsonl --limit 1
~~~

## How far ahead should a check look? / 比较多少步才够？

The slider shows that 14 steps cover every observed flip. To test how that choice depends on the sample, hold out all six prompts from one seed. On the other 19 seeds choose the shortest window that catches every training flip. Repeat once per seed. This retrospective test catches **12 of 13** flips, with **61** additional alerts among 107 pairs whose scores agree. Seed 1018 is the exception. Its 12-digit target at position 50 diverged at step 14, two steps beyond that fold's cutoff. An alert detects different generated IDs, which can still give the same score.

回放全部数据时，第 14 步能覆盖所有翻转。把同一种子的六条提示整组留出，在另外 19 个种子上挑出覆盖全部训练翻转的最短窗口，轮换 20 次。这个回顾性测试发现 **13 次中的 12 次**，还标记了正误相同的 107 对中的 **61 对**。例外是种子 1018，答案长度 12、位置 50。两条输出到第 14 步才不同，比这轮训练选出的窗口晚了两步。

[All folds and six subgroups / 各轮及六个子组](folds.json) · [Recompute / 复算](../../veritas/seed_audit.py)

AI assisted with design, development, execution, verification and writing. 实验设计、开发、运行、核对和写作使用了 AI 辅助。
