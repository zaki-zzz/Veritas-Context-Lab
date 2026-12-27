# Second-family calibration · 第二模型家族校准

This integration test exercises [the same collector and scoring path](CALIBRATION.md) on the [pinned SmolLM2-360M-Instruct export](https://huggingface.co/HuggingFaceTB/SmolLM2-360M-Instruct/tree/a10cc1512eabd3dde888204e902eca88bddb4951). The question IDs, text and order stay fixed. The tokenizer, model and host may differ. Interpret any differences as observations for these configurations.

相同题号、文本和顺序，使用 SmolLM2-360M-Instruct 的量化 ONNX 导出。对照已有 Qwen 校准记录。模型、分词器和运行平台均可能变化，不单独归因于某个因素。

## What the nine rounds missed · 九轮漏掉了哪些题

**Only one missed question was shared.** The same nine rounds measured all 45 pairs on every question. Relative to all 945 complete matchings, they missed 27 strict losses on Qwen and 10 on Smol. Rechecking only the 27 Qwen misses on Smol would find one of Smol's ten misses.

**两套配置只共同漏了 1 道题。** 固定九轮测完全部 45 对，对照每题 945 套完整配对，Qwen 漏了 27 题，Smol 漏了 10 题。只拿前者的漏检清单去检查后者，会错过后者 10 道中的 9 道。

| Questions out of 200 / 按题统计 | Qwen2.5-0.5B INT8 · Windows | SmolLM2-360M INT8 · Linux |
|---|---:|---:|
| Strict loss possible / 存在首选严格落败 | 104 (52%, 95% CI 44.84–59.10%) | 52 (26%, 20.07–32.66%) |
| Strict loss missed / 九轮漏掉严格落败 | 27 (13.5%, 9.09–19.03%) | 10 (5%, 2.42–9.00%) |
| At least one winner unseen / 至少漏掉一个可达首选 | 46 | 13 |
| Initially correct / 初始答对 | 22 | 10 |
| Correctness can change / 对错可变 | 22 | 11 |
| Correctness change missed / 九轮漏掉对错变化 | 10 | 3 |

| Event / 事件 | Both / 共有 | Qwen only / 仅 Qwen | Smol only / 仅 Smol | Neither / 都没有 |
|---|---:|---:|---:|---:|
| Strict loss / 严格落败 | 28 | 76 | 24 | 72 |
| Missed strict loss / 漏检 | 1 | 26 | 9 | 164 |

The initial leader wins the adjacent pairing. A strict loss requires a higher-scoring rival in some matching. Each pair keeps its measured row order and the score includes the newline after the letter. Both exports had zero top ties. The table gives descriptive 95% Clopper–Pearson intervals across 200 questions, with no test of a model effect. Each question is counted once per row. The 945 matchings reuse the same scores.

On Smol, 6 questions could switch from correct to incorrect, 5 in the reverse direction and 41 only between wrong answers. Initial accuracy was low on both exports. These are calibration observations under one scoring protocol. They do not quantify deployment risk, and leave the separate evaluation lock unchanged.

首选取自相邻配对。只要一种配对让其他选项分数更高，就计作严格落败。各对保留实测行序，得分包含字母后的换行。两套配置均未出现最高分平局。区间为按 200 题计算的描述性 95% Clopper–Pearson 区间。每行每题只计一次，945 套配对共用原始得分。

Smol 有 6 题可由对转错、5 题可由错转对、41 题只在错误选项间切换。两个配置的初始正确率均较低。这些数据限于当前计分方式和校准题集，不能据此估计上线风险或模型优劣。独立留出方案保持不变。

[Linux run](https://github.com/zaki-zzz/Veritas-Context-Lab/actions/runs/52089740478) · [Smol scores](evidence/calibration-smol.jsonl) · [Smol aggregates](evidence/smol-summary.json) · [Qwen scores](evidence/calibration-int8.jsonl) · [Qwen correctness](evidence/calibration-correctness.json)

```sh
python -B reproduce.py
python -B -m veritas.choice_coverage --source ../test.parquet
python -B -m veritas.family_comparison --source ../test.parquet
```

The first command checks score-based counts, the paired tables and aggregate arithmetic. Only the last two commands verify the correctness results against the original answer key. They require DuckDB and fsspec.

首条命令离线核对得分、交集和汇总恒等式。后两条使用原题库逐题核对真实答案，需要 DuckDB 与 fsspec。

## Input check · 输入预检

| MMLU-Pro split | Items | Minimum | Median | Maximum |
|---|---:|---:|---:|---:|
| Calibration / 校准 | 200 | 48 | 172.5 | 693 |
| Evaluation inputs only / 留出仅输入 | 1,000 | 50 | 166 | 1,669 |

Numbers in the last three columns are prompt token counts. All ten space-prefixed letters and the newline must each encode as one token and preserve their boundaries when joined to the original prompt. `python -B reproduce.py` checks the ordered descriptors offline. Score collection is restricted to the calibration split.

后三列为提示词元数。十个带空格的选项字母和换行符都须各占一个词元，拼回原始提示后仍须保持边界。离线命令检查题单和有序输入摘要。新测量只运行 200 道校准题。千题预检不提供模型得分。

## Run · 实测

The [Linux integration workflow](.github/workflows/smol-integration.yml) pins the wheels, model and source digests. To repeat it locally, place `tokenizer.json` and `onnx/model_quantized.onnx` together under a new model directory as `tokenizer.json` and `model_quantized.onnx`. Use the [pinned Parquet](HELDOUT.md) and a new run directory. Keep data and model files outside this repository.

Linux 工作流锁定依赖与文件摘要。在独立环境中将分词器和量化模型放在同一目录。下方命令假设输入均在仓库外。每次重测使用新目录，不拼接先前进程留下的记录。

```sh
python -m pip install numpy==2.5.5 onnxruntime==1.32.0 tokenizers==1.0.1 duckdb==2.0.1 fsspec==2026.9.0
python -B -m veritas.smol_calibration inputs --source ../test.parquet --root ../model
python -B -m veritas.smol_calibration collect --source ../test.parquet --root ../model --output ../run
python -B -m veritas.smol_calibration verify ../run --source ../test.parquet --export ../smol.jsonl --report ../summary.json
```

One prefill, 45 fixed-orientation pairs and a repeated pair per question give 9,400 calls. Validate cache digests and repeat equality before comparing all 945 matchings with the exact guard, fixed wheel and per-option counts. Zero changes are allowed. The answer file is joined only in verification. Report both correctness and choice changes per question.

每题 47 次调用。核对缓存与重复首对后，逐题对照 945 套配对、精确边距、固定九轮和逐选项计数。零变化也完整记录。只在核验阶段关联标准答案，按题区分首选和对错变化。

## Related work · 查重 2026-12-27

[Abbas et al.](https://arxiv.org/html/2611.32848v1) already investigated quantization and batch composition. [HQQ cache experiments](https://arxiv.org/html/2610.06251v1) separate numerical correctness and text changes. The test here asks whether the same measured-pair audit works on another tokenizer and ONNX graph. It cannot isolate the operator causing a change.

前人已研究量化与混批，也已区分文本和正确性。本次检验同一套配对核查在另一分词器与 ONNX 计算图上的表现。
