# Llama 3.2 3B integration · Llama 3.2 3B 兼容性检查

The [pinned ONNX export](https://huggingface.co/onnx-community/Llama-3.2-3B-Instruct-ONNX/tree/20a709c49b57c1bbd761a54344a8b5eb5ad8939c) uses 28 layers with eight KV heads of width 128. Earlier Qwen and Smol runs used width 64. The [graph preflight](evidence/llama-layout.json) checks 59 inputs, 57 outputs, 254 external tensor references, and the [ordered tokenizer inputs](evidence/llama-inputs.json). It runs without loading any external weights.

**Calibration endpoints.** The shortest and longest prompts have 48 and 670 tokens (indices 167 and 99). The [integration job](.github/workflows/llama-integration.yml) checks exact sizes and hashes before passing those two prompts through the CPU runtime. It collects one prefill, 45 two-row decodes and one repeated pair per prompt. Both cache integrity and the repeated scores must match. The verifier compares the certified worst margin with all 945 pairings per prompt. No other question is scored.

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

## Prior work · 查重 2026-12-27

The model export and its runtime already exist. [Prior batch-context work](https://arxiv.org/html/2611.32848v1) studies changes under quantization. This integration checks the existing Veritas paired scorer against a different decoder layout. It provides no new estimate of a change rate.

模型导出及推理引擎由上游提供。此处验证 Veritas 配对计分器能否适配不同缓存布局。已有研究已讨论量化与混批的影响。
