# What can one newline change? · 一个换行符能改变多少答案？

[Explore the 80 questions](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/words/?en&model=smol&row=6) · [中文交互图](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/words/?zh&model=qwen&row=12) · [Plan](../WORDS-PLAN.md) · [All comparisons](summary.json)

Jack’s entry is **blue**. On [question 6](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/words/?en&model=smol&row=6), SmolLM2 gives blue a lead of 0.1205 nats over red. Score the newline by continuing a saved prefix and red leads by 0.07556. Blue loses 0.4619 nats and red loses 0.2413. Both word scores stayed fixed.

第 6 题，Jack 登记的是 **blue**。固定每个候选词的得分，只换后面那个换行符的打分方法，blue 的总分下降 0.4619，red 下降 0.2413，原本领先的 blue 就落后了。

## Primary comparison · 主要比较

R adds a full-pass newline score to a shared-prefix word score. K takes that same word score and adds the newline score obtained by feeding the word into the saved prefix cache. Both score the same text. R is the hybrid approximation from the [digit study](../cancel/README.md). J versus K below compares the complete scoring paths.

R 把同一前缀向量给出的词分与整段前向的换行分相加，沿用数字实验的混合近似。K 使用完全相同的词分，但将单词单独送入前缀缓存，再算换行分。完整计分路径的对比见下方 J→K。

| Export / 导出 | Changed /80 换首选 | Gain 变对 | Loss 变错 | Registers /40 表 | Both 两题皆变 | Reversals /3600 换序 | >10⁻⁶ 双侧 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Qwen2.5 0.5B INT8 | 31 | 10 | 4 | 27 | 4 | 637 | 637 |
| SmolLM2 360M INT8 | 20 | 6 | 3 | 18 | 2 | 359 | 359 |
| Qwen2.5 0.5B FP32 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

Each of 40 registers supplies two questions. Every changed winner cleared a top-two gap of 10⁻⁶ nats on both sides. No tied winners occurred. With Qwen INT8, 17 of the 31 changes traded one incorrect answer for another. FP32 still showed a maximum absolute newline shift of 1.4816e-05 nats.

每张表提供两道题。所有首选变化在两侧都超过百万分之一纳特的领先幅度，无并列首选。量化 Qwen 换了 31 次首选，其中 17 次从一个错答案换到另一个错答案。全精度 Qwen 没换首选，换行分的最大绝对变化为 1.4816e-05 纳特。

| Export / 导出 | Colors 颜色 /20 | Animals 动物 /20 | Cities 城市 /20 | Symbols 符号 /20 | First 首 /40 | Last 末 /40 |
|---|---:|---:|---:|---:|---:|---:|
| Qwen2.5 0.5B INT8 | 10 | 6 | 8 | 7 | 16 | 15 |
| SmolLM2 360M INT8 | 4 | 6 | 3 | 7 | 6 | 14 |
| Qwen2.5 0.5B FP32 | 0 | 0 | 0 | 0 | 0 | 0 |

## Scores and controls · 计分与对照

J sums eleven shared targets, one word and a newline from a full pass per candidate. S keeps only the last two terms of those exact outputs. P uses just the word from the shared vector and omits the newline. Columns J through P count correct sole winners. Arrows count questions where the top set changes. All denominators are 80.

J 按候选逐个整段计算，累加 11 个共同目标、一个词和换行。S 从同一份输出中只取最后两项。P 只看共用向量给出的词分，目标少了换行，单独解读。单字母列为答对题数，箭头列为首选集合改变的题数，每列共 80 题。

| Export / 导出 | J | S | R | K | P | J→S | S→R | S→K | J→K |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Qwen2.5 0.5B INT8 | 23 | 23 | 24 | 30 | 34 | 27 | 25 | 44 | 46 |
| SmolLM2 360M INT8 | 28 | 49 | 45 | 48 | 48 | 36 | 25 | 24 | 43 |
| Qwen2.5 0.5B FP32 | 75 | 75 | 75 | 75 | 77 | 0 | 0 | 0 | 0 |

## What a top-two check misses · 只盯前两名会漏掉什么

In [Qwen question 12](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/words/?en&model=qwen&row=12), white leads gray and black. Black starts third, passes white and wins. Gray never catches white. The slider interpolates saved scores linearly from R to K. For original leader i and challenger j, let g = Rᵢ − Rⱼ and h = Kⱼ − Kᵢ. If h ≥ 0, they meet at g / (g + h). Take the minimum over challengers. A strict lead larger than the range of K − R guarantees stability. These elementary checks and the absolute shifts below are exploratory. The intermediate scores represent arithmetic only.

[第 12 题](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/words/?zh&model=qwen&row=12)里，量化 Qwen 原本把 white、gray、black 排在前三。第三名 black 反超，而第二名 gray 从未追上 white。把两端分数做线性插值，原领先幅度为 g、终点对手领先 h ≥ 0 时，在 g / (g + h) 处追平。取所有对手的最小值。若原领先幅度大于分数变化的极差，首选一定不变。这些简单计算和偏移统计是事后分析。滑杆中间位置没有运行模型。

| Export / 导出 | Median absolute shift 中位数 | Max 最大值 | Stable by bound 保证不变 | First challenger below #2 首先追平者排第三及以后 | #2 never caught #1 on changed rows 前两名比较漏报 |
|---|---:|---:|---:|---:|---:|
| Qwen2.5 0.5B INT8 | 0.73493 | 8.5121 | 7 | 10 | 7 |
| SmolLM2 360M INT8 | 0.48354 | 2.3223 | 19 | 4 | 3 |
| Qwen2.5 0.5B FP32 | 2.934e-06 | 1.4816e-05 | 80 | 0 | 0 |

## Scope and previous work · 范围与已有工作

The [inputs](inputs.jsonl) were [frozen before inference](https://github.com/zaki-zzz/Veritas-Context-Lab/commit/bbcbadd) after the digit study. Each domain rotates ten words through ten names. First and last always mean Alice and Jack respectively. Position is confounded with name and order of execution. Related prompts and candidate pairs preclude an independent-sample interpretation. These are fixed English completions on three CPU exports. The comparison also changes runtime shapes and execution paths. It cannot isolate one quantizer, predict chat behavior or measure speed.

数字实验后先固定本轮输入。四组各十次循环移位，首行始终问 Alice，末行始终问 Jack。位置、姓名和候选执行顺序相互混杂。题目和候选对有关联，不能当作独立抽样。这份数据描述三份 CPU 模型对固定英文答案的打分。计算形状和执行路径一起改变，无法单独归因于量化，也没有测对话生成和速度。

[Patodiya](https://arxiv.org/abs/2609.04748) studied generation under cache hits and recomputation. [Xie et al.](https://arxiv.org/abs/2609.39816) reported changes to likelihood-based choices under altered future text. [vLLM #54035](https://github.com/vllm-project/vllm/issues/54035) reports a GPU FP8 path discrepancy. The [evaluation harness](https://github.com/EleutherAI/lm-evaluation-harness/blob/main/README.md) already documents cache reuse. [ORT GenAI](https://github.com/microsoft/onnxruntime-genai/blob/main/src/python/python.cpp) exposes logits and [Optimum ONNX](https://github.com/huggingface/optimum-onnx/blob/main/optimum/onnxruntime/modeling_decoder.py) accepts past key/value tensors. We reuse ONNX Runtime directly to keep the word vector fixed and measure only the final target’s contribution to ranking.

已有研究涉及缓存命中与重新计算、后文对似然排名的影响，工程实现也支持缓存复用。这里直接调用 ONNX Runtime，保存两个路径的换行分和共同词分，可以逐题拆解最后一项如何影响排名。

## Reproduce · 复算

Run from the repository root with standard Python. 从仓库根目录运行，复算仅需 Python 标准库。

~~~sh
python -m veritas.words_audit
python -m unittest discover -s tests -p test_words.py
~~~

[Collector](../../../veritas/words_run.py) · [Score audit](../../../veritas/words_audit.py) · [Qwen INT8](qwen.jsonl) · [SmolLM2 INT8](smol.jsonl) · [Qwen FP32](fp.jsonl)

Each export has 80 × 21 calls with batch one and five intra-op threads. The cached lengths are 74 for Qwen and 80 for SmolLM2. One call saves the prefix and ten full passes alternate with ten single-word continuations. Cache digests matched before and after each group. Each record stores binary64 log probabilities and digests of logits. The audit compares rational sums exactly. No rows excluded.

每份导出 1,680 次前向，共 5,040 次。批量为 1，算子内线程数为 5。Qwen 缓存 74 个词元，SmolLM2 缓存 80 个。每题一次建缓存，再交替执行十次整段和十次单词续算，分支前后缓存摘要相同。保存双精度对数概率和输出摘要，按精确有理数求和比较，全量保留。

For optional fresh inference use onnxruntime 1.32.0, numpy 2.5.5 and tokenizers 1.0.1. Each local folder holds tokenizer.json and the ONNX files at its root. See [model hashes](../../../veritas/words.py), [Qwen weights](https://huggingface.co/onnx-community/Qwen2.5-0.5B-Instruct/tree/22942cb7d7ba4cc81bb4673549ca4d4614469b5e) and [SmolLM2 weights](https://huggingface.co/HuggingFaceTB/SmolLM2-360M-Instruct/tree/a10cc1512eabd3dde888204e902eca88bddb4951). Collect into an empty directory. Use a separate checkout for the last command as it replaces the published measurements.

重新推理可按上述版本和权重准备，模型与分词文件放在各自目录顶层。使用空输出目录，最后一条命令会更新结果文件，请在独立副本中执行。

~~~sh
python -m veritas.words_run --name smol --root SMOL --output RUN
python -m veritas.words_run --name qwen --root QWEN --output RUN
python -m veritas.words_run --name fp --root QWEN --output RUN
python -m veritas.words_audit --collect RUN
~~~

## Second host · 第二台机器

Devin ran the [same collector](https://github.com/zaki-zzz/Veritas-Context-Lab/commit/b1d6b281f25a7d7cee781b5d34e2d4fab72c81a4) on Ubuntu before the Windows results went public. The [agent report](ubuntu.json) covers 80 SmolLM2 questions and 1,680 calls. A separate Fraction calculation agrees on all 20 changed question numbers, 359 strict reversals and the correct counts of 45 and 48. Its aggregate digest matches the Windows record. The digest concatenates ASCII hex for the prefix vector and state, then each choice’s full and continuation outputs in numerical order, across prompts 1–80. The archive contains the reported Ubuntu summary and Windows records. Both hosts share the same inference code.

在 Windows 结果公开前，Devin 在 Ubuntu 上用同一采集器复跑了 SmolLM2 的 80 题，另写计分程序。输出与缓存的汇总摘要、20 道首选变化的题号、359 对严格换序、答对 45 和 48 题的统计均一致。仓库保存 Ubuntu 的报告摘要和 Windows 原始分数。两端共用推理代码。
