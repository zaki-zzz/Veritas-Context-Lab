# Llama 3.2 3B integration · Llama 3.2 3B 兼容性检查

[Replay the completed 200-item run and inspect the two shared prompts · 复算完整 200 题与两道跨任务对照](LLAMA-CALIBRATION.md)

The [pinned ONNX export](https://huggingface.co/onnx-community/Llama-3.2-3B-Instruct-ONNX/tree/20a709c49b57c1bbd761a54344a8b5eb5ad8939c) uses 28 layers with eight KV heads of width 128. Earlier Qwen and Smol runs used width 64. The [graph preflight](evidence/llama-layout.json) checks 59 inputs, 57 outputs, 254 external tensor references, and the [ordered tokenizer inputs](evidence/llama-inputs.json). It runs without loading any external weights.

**Calibration endpoints.** The shortest and longest prompts have 48 and 670 tokens (indices 167 and 99). The [integration job](.github/workflows/llama-integration.yml) checks exact sizes and hashes before passing those two prompts through the CPU runtime. It collects one prefill, 45 two-row decodes and one repeated pair per prompt. Both cache integrity and the repeated scores must match. The verifier compares the certified worst margin with all 945 pairings per prompt. This two-prompt mode scores no other questions.

[固定的计算图](evidence/llama-layout.json)包含 28 层、8 个 KV 头、每头宽 128。旧执行器的头宽为 64。预检不加载外部权重，检查输入输出、外部张量引用和两组题单的分词承诺。实际推理仅取校准集第 167 和第 99 题，分别对应最短和最长提示。每题 47 次调用，验证缓存、重复首对和全部 945 套配对的最差分差。两点检查只能验证兼容性。

## Measured check · 实测回执

[Linux CPU run](https://github.com/zaki-zzz/Veritas-Context-Lab/actions/runs/52092658152) · [Two score records](evidence/llama-check.json)

Both prompts passed all 47 calls, including the repeated pair. The two target margins and witnesses agreed with exhaustive enumeration. To replay the measured scores without installing ONNX or downloading weights, use the following command.

长短两题均通过首对复测和缓存检查，两个最差分差与反例均由穷举核对。复算现有回执只需 Python 标准库。

```sh
python -B -m veritas.llama_integration --verify evidence/llama-check.json
```

## Run · 运行

Use the pinned CPU wheels, model files and dataset from the workflow. Keep the three metadata files and external weights in one directory. Follow the [model provider's terms](https://www.llama.com/llama3_2/license/). This repository contains no weights or tokenizer.

按工作流固定依赖、模型版本和数据文件。把三个元数据文件及外部权重放在同一目录。遵守模型提供方的许可条款。仓库只保留输入摘要与测试代码。

```sh
python -B -m unittest tests.test_llama_integration
python -B -m veritas.llama_integration --root ../model --source ../test.parquet --output ../check.json
python -B -m veritas.llama_integration --verify ../check.json
```

## Full calibration integration · 全量校准兼容性测试

The full mode checks the same 200 fixed prompts as the [Qwen and Smol calibration](SMOL-CALIBRATION.md). The two endpoint scores are only a regression reference. Full mode starts from the first item in a new directory. It repeats all 47 calls per item, for 9,400 calls. It also compares the two previously measured prompts across processes. A disagreement is reported in `endpoints` and is distinct from a failed within-item repeat.

完整模式与 Qwen、Smol 使用同一批 200 题、同一选项顺序和计分规则，重新测量所有题目。两个已测端点只用于比较跨进程差异。每题的首对重复必须一致。原来的 1,000 道留出题不参与打分。

```sh
python -B -m veritas.llama_calibration collect --source ../test.parquet --root ../model --output ../fresh
python -B -m veritas.llama_calibration verify ../fresh --source ../test.parquet --export ../llama.jsonl --report ../summary.json
python -B -m veritas.llama_calibration verify ../llama.jsonl
```

Omit `--source` during verification for a label-free replay. Installing the [workflow dependencies](.github/workflows/llama-integration.yml) and obtaining the pinned model are necessary for fresh inference only. The source-backed replay uses DuckDB and fsspec. A file named `STOP` in the run directory or its parent stops collection between items. Restarts use a fresh directory. A partial process cannot enter the summary.

Each of the eight three-bit masks denotes membership in a particular event for Qwen, Smol and Llama in that order. For example, `101` counts events observed on the first and third configurations only. The events are a possible strict loss of the adjacent leader and a loss missed by the nine fixed rounds. The eight counts sum to the number of matched questions for each event. The three model configurations differ in tokenizer, graph and potentially host, so this comparison cannot isolate why a decision changed.

每张交集表按 Qwen、Smol、Llama 的顺序用三个二进制位标记一题是否发生该事件。比如 `101` 仅在第一、第三套配置出现。严格落败与九轮漏检分别统计。八格加总必须等于题数，合并末位后必须还原前两套配置的结果。验证时不提供 `--source` 可离线复算。运行目录或上一级出现 `STOP` 时在题间停止，部分记录不参与汇总。

**Two-record regression fixture / 两题回归样例.** In the earlier two measured prompts both strict-loss masks are `100` and both miss masks are `000`. These counts validate the three-way join on known inputs. 两道已有实测记录的严格落败均仅在 Qwen 上出现。两道都不属于九轮漏检。这个样例仅验证跨配置的对齐逻辑。

## Prior work · 查重 2026-12-27

The model export and its runtime already exist. [Prior batch-context work](https://arxiv.org/html/2611.32848v1) studies changes under quantization. The two-item integration test checks a different decoder layout. The separate full run reports rates for the calibration split.

模型导出及推理引擎由上游提供。此处验证 Veritas 配对计分器能否适配不同缓存布局。已有研究已讨论量化与混批的影响。
