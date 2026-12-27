# Second-family calibration · 第二模型家族校准

This integration test exercises [the same collector and scoring path](CALIBRATION.md) on the [pinned SmolLM2-360M-Instruct export](https://huggingface.co/HuggingFaceTB/SmolLM2-360M-Instruct/tree/a10cc1512eabd3dde888204e902eca88bddb4951). The question IDs, text and order stay fixed. The tokenizer, model and host may differ. Interpret any differences as observations for these configurations.

相同题号、文本和顺序，使用 SmolLM2-360M-Instruct 的量化 ONNX 导出。对照已有 Qwen 校准记录。模型、分词器和运行平台均可能变化，不单独归因于某个因素。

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
