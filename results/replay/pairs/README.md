# Can a different partner change who wins? · 换个搭档，第一名会变吗？

[Try a swap](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/pairs/?en&model=qwen&row=5&pair=5) · [中文交互实验](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/pairs/?zh&model=qwen&row=5&pair=5) · [Check your own scores / 检查自己的分数](TOOLS.md) · [Frozen plan / 预先方案](../PAIRING-PLAN.md) · [Full counts / 逐题结果](summary.json)

The register says **Alice → green**. In the Windows Qwen INT8 run, pair blue with gold and **blue** wins. Exchange yellow and gold between the red and blue calls and **green** wins. Green keeps the same partner, gray. Its score stays put.

第 5 题，Alice 登记的是 **green**。在本次 Windows 的 Qwen INT8 实验中，blue 和 gold 一起计算时，第一名是 **blue**。让 red 和 blue 交换搭档，第一名就变成 **green**。green 始终和 gray 一起算，分数没动。

| Candidate / 候选 | [5](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/pairs/?en&pair=5) partner / 搭档 | Score / 分数 | [29](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/pairs/?zh&pair=29) partner / 搭档 | Score / 分数 |
|---|---|---:|---|---:|
| blue | gold | **−12.394856** | yellow | −12.531575 |
| green | gray | −12.482222 | gray | **−12.482222** |

## Windows grid · 80 题主实验

Each of 40 synthetic registers has two questions. Every candidate has a fixed score from one prefix vector. Add the log probability of a newline after that word, computed in a two-row call with identical copies of the prefix cache. The first five words always occupy row 0 and the other five always occupy row 1. Five calls score all ten words. A schedule simply assigns the five partners. We tested every assignment using 25 measured cross-group pairs.

每张英文合成登记表分别问首行和末行，共 40 张、80 题。每个词从同一前缀向量取分，再加上这个词后接换行的对数概率。两行输入使用相同的缓存副本，前五个词永远在第一行，后五个永远在第二行。每个方案用五次双行调用算完十个词。实测跨组的 25 个词对，再拼出全部 120 种配对。

| Export / 模型 | Top set changes / 换首选 | Key enters or leaves top / 对错改变 | Any reversal / 任意换序 | Registers affected / 受影响的表 | One swap changes top / 单次交换改首选 |
|---|---:|---:|---:|---:|---:|
| Qwen2.5 0.5B INT8 | **21/80** | 12/80 | 79/80 | 18/40 | 2,484/48,000 |
| SmolLM2 360M INT8 | **10/80** | 6/80 | 78/80 | 10/40 | 1,194/48,000 |
| Qwen2.5 0.5B FP32 | **0/80** | 0/80 | 0/80 | 0/40 | 0/48,000 |

The first three columns count questions. A reversal requires two candidates to trade places strictly. With a margin over 0.000001 nat on both sides, the reversal counts are 79, 78, 0 in table order. For each assignment there are ten possible exchanges and each exchange can be traversed twice, so 120 × 10 / 2 = 600 distinct exchanges per question. Swap counts are descriptive follow-ups. None of these schedules are independent trials. The table shifts also reuse the same words.

前三列统计题数。换序要求两个候选在两个方案中严格反超对方。要求两边分差都大于百万分之一纳特时，按表格顺序有 79、78、0 题出现换序。 每个配对方案可任选两组交换搭档，共十种操作，来回只计一次，每题有 120 × 10 / 2 = 600 种单次交换。交换次数属于补充分析。这些配对共用测量值，各登记表也会重复用词。

The biggest fixed-slot swap counts in the INT8 runs were [Qwen question 9](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/pairs/?en&row=9) with **240/600** and [SmolLM2 question 6](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/pairs/?en&model=smol&row=6) with **228/600**. Allowing row changes uses all 45 pairs and all 945 schedules. Top sets then varied on **24, 16, 0** questions in table order. The lower index occupies row 0 in this wider analysis.

单次交换最容易改变首选的量化样本是 Qwen 第 9 题（240/600）和 SmolLM2 第 6 题（228/600）。放宽行号后，编号小的词放在第一行，全部 45 对能组成 945 种方案，按表格顺序有 **24、16、0** 题换首选。

## Where the example stops working · 第 5 题在哪里失效

| Run / 运行环境 | Winner counts / 第一名次数 | Changed swaps / 交换后变化 |
|---|---|---:|
| [Windows original / 原版](qwen.jsonl) | blue 108 · green 12 | 72/600 |
| [Ubuntu original / 复测](ubuntu-q5.json) | gray 120 | 0/600 |
| [Windows row-local / 逐行投影](row-q5.json) | green 120 | 0/600 |

**Direct replay.** We chose question 5 after seeing the first Windows results. In a fresh session we ran both complete schedules, repeated both with rows reversed and ran ten single-row calls. The 20 two-row calls gave the original scores and output hashes after accounting for row order. The solo calls matched the [earlier K runs](../words/). The UI numbers schedules from 1. The [control](control.json) uses zero-based indices 4 and 28.

**直接复跑。** 看到首批结果后选定第 5 题。新建会话，实际执行两套完整方案，再颠倒每对词的行号重跑，另做十次单行调用。校正行号后，20 次双行调用的得分和输出摘要都与最初测量一致，单行调用也与先前的 K 记录一致。页面从 1 开始编号，对应原始记录中的 4 和 28。

**Second host.** The Ubuntu run used the same export, runtime versions and input digest. Its Qwen prefix logits, cache and word scores already differed. [All four direct replays](ubuntu-control.json) and the solo run picked gray. This comparison changes the machine and operating system together. The source of the discrepancy remains open. For SmolLM2 the eight Ubuntu checks covered indices 1, 2, 21, 22, 41, 42, 61 and 62. Seven files matched byte for byte. [Question 42](ubuntu-smol42.json) differed in one binary64 score by 2⁻⁵². All output hashes and winners agreed. The [manifest](ubuntu.json) records the independently reported hashes. The audit reconstructs all eight original files and verifies their combined digest.

**跨主机。** Ubuntu 采用同一份模型、运行库版本和输入。Qwen 在配对前的前缀输出、缓存和词分就有差异，四次完整复跑和单行对照都选了 gray。主机和操作系统一起变化，原因尚待定位。SmolLM2 抽查四类登记表各两道题，七份记录逐字节一致，第 42 题只有一个双精度分数相差 2⁻⁵²。全部输出摘要和赢家一致。复算会重建八份原始文件并验证合并摘要。

**Row-local intervention.** The [experimental graph](../../../veritas/row_graph.py) splits activations at 96 dynamic quantizers and rejoins the float outputs of 168 integer projections after rescaling. The initializer bytes and original prefix stay fixed. For each word the output hashes were identical across all nine partners. The largest absolute newline-score gap from a solo call was 0.00001215 nat. This edit changes projection shapes as well as the scope of [dynamic quantization](https://onnx.ai/onnx/operators/onnx__DynamicQuantizeLinear.html). We tested this variant on one question. There is no throughput measurement.

**逐行干预。** 在 96 个动态量化点拆分两行激活，168 个整数投影各自恢复浮点值后再合并。初始权重字节和原始前缀不变。对每个词，九个搭档下输出摘要完全一致。和单行推理相比，换行分最大仍差 0.00001215 纳特。这个改动同时改变了量化统计范围和投影形状，只复测了这一题，未测吞吐量。

## Prior work · 相关工作

[Thinking Machines](https://thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference/) explains batch invariance. [vLLM](https://github.com/vllm-project/vllm/blob/main/tests/v1/determinism/test_batch_invariance.py) includes batch-invariance checks. [Option-order studies](https://arxiv.org/abs/2308.11483) change how choices are presented. Here the text stays fixed. Our contribution is a reproducible test of joint rankings across feasible two-row assignments, an exact [worst-margin checker](TOOLS.md) and a directly replayed disagreement between two hosts.

批次不变性已有[中文介绍](https://hub.baai.ac.cn/view/48830)和[开源实现](https://github.com/thinking-machines-lab/batch_invariant_ops)。本次用同一题面和同一组候选，检查可以实际执行的配对如何影响整个排名，提供最差分差检查工具和跨主机复跑数据。

## Reproduce · 复算

[Qwen INT8](qwen.jsonl) · [SmolLM2 INT8](smol.jsonl) · [Qwen FP32](fp.jsonl) · [Collector](../../../veritas/pair_run.py) · [Audit](../../../veritas/pair_audit.py) · [Tests](../../../test_pair_replay.py)

~~~sh
python -B -m veritas.pair_audit
python -B -m unittest test_pairing test_partner_guard test_pair_replay
~~~

Use Python 3.10+ in the repository root. The standard-library audit recomputes each assignment from the saved binary64 scores using exact integer arithmetic. A second path using fractions checks all fixed-slot winners and worst margins. The display rounds scores to six decimals. Each raw pair is [i, j, logp_i, logp_j, digest_i, digest_j]. The main grid uses 80 × 3 × (1 prefix + 45 pairs + 1 repeat) = **11,280 calls**, before the follow-ups.

用 Python 3.10 及以上版本在仓库根目录运行。标准库复算从保存的双精度数开始，用整数精确比较。另一路分数运算复核所有固定行号方案的赢家和最差分差。页面将得分显示到小数点后六位。每条原始记录依次存两个词的编号、两个换行分和两个输出摘要。主实验每题一次前缀、45 对和一次复跑，共 **11,280 次调用**，补测另计。

For fresh inference follow [the model and version pins](../words/README.md). Use a separate checkout and empty output directory. The final command replaces the bundled results only if the audit accepts the historical controls. A different host may produce different logits. Preserve its raw files separately. For the optional edited graph use onnx 1.24.0 and protobuf 7.37.1. Use the original model for the prefix. The edited graph takes exactly two rows.

重新推理时按[原实验](../words/README.md)准备模型和运行库。在独立副本中指定空的输出目录。最后一条命令通过历史对照检查才会替换内置结果。若主机输出不同，请单独保留新数据。可选的改图步骤使用 onnx 1.24.0 和 protobuf 7.37.1，前缀用原版，改图只支持两行。

~~~sh
python -m veritas.pair_run --name qwen --root QWEN --output RAW
python -m veritas.pair_run --name smol --root SMOL --output RAW
python -m veritas.pair_run --name fp --root QWEN --output RAW
python -m veritas.pair_control QWEN RAW/control.json
python -m veritas.row_graph QWEN/model_quantized.onnx RAW/rows.onnx
python -m veritas.row_run QWEN RAW/rows.onnx RAW/row-q5.json
python -m veritas.pair_audit --collect RAW
~~~
