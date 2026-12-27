# Can nine schedules find every loss? · 九轮配对能找到所有落败情形吗？

**Calibration only.** One Windows CPU process, Qwen2.5-0.5B-Instruct dynamic INT8, 200 ten-choice MMLU-Pro items. The [split and comparison](HELDOUT.md) were fixed in [the input commit](https://github.com/zaki-zzz/Veritas-Context-Lab/commit/7a0249c9846dfa8d24abe269421cd9dfdbb34f70). The 1,000 evaluation items are separate.

**仅为校准。** 同一进程按相邻配对选出每题的初始首选，在 945 种合法调度里检查是否存在使它严格落败的配对。每对固定小编号在前，复用同一份实测分数。每题计一次，未将 1,000 道留出题纳入本次分析。

| Quantity / 指标 | Count / 题数 | Interpretation / 含义 |
|---|---:|---|
| Strict losses / 至少一种严格落败 | 104 / 200 | 52.0% (95% CI 44.84–59.10%) |
| Missed by the fixed wheel / 固定九轮漏检 | 27 / 200 | 13.5% (95% CI 9.09–19.03%) |
| Missed across 640 anchored wheels / 640 套轮转的漏检范围 | 18–38 | Each wheel uses every edge once / 各自用完 45 对 |
| Missed by the exact guard / 精确认证漏检 | 0 / 200 | All margins and witnesses checked / 最差边距与见证逐题穷举核对 |
| Initial ties and worst-case ties / 初始与最差并列 | 0, 0 | Strict comparison / 严格比较 |
| Independent extrema abstentions / 独立极值弃答 | 108 / 200 | Four more than exact / 比精确认证多 4 题 |
| Fitted low-margin routes / 拟合阈值触发回退 | 174 / 200 | 87%, selected in sample / 同集拟合 |

The fixed wheel detects 77 of 104 losses. Two rows can attain their separate extremes on mutually incompatible pairs. Accounting for compatibility certifies four additional items with the same measurements. This is a smaller improvement than the comparison with checking nine complete schedules. All three methods require the 45-edge table here. Replaying its scores is cheaper than collecting them.

The fitted cutoff is **156678746279263/140737488355328** nats. Apply it to the gap between the top two adjacent-schedule scores, routing equality as well. The maximum gap among calibration losses covers them by construction. The observed route rate leaves little room to assume rare fallback. A batch-one reference requires a separate measurement. No accuracy, canonical agreement, latency saving or deployment guarantee follows from this table.

固定轮转找到 104 道中的 77 道。独立极值允许不可能同时出现的两个搭档组合。剔除这种情况只多确认 4 道稳定题，三个方法都先取得 45 对结果。按校准集中发生落败的最大初始分差设阈值，等于阈值时也回退。覆盖全部校准落败是阈值定义带来的结果。没有实测单条参考的一致性、答题准确率或服务提速。

Two-sided Clopper–Pearson intervals use a binomial item model with endpoints stored outwards at one part per million. They describe uncertainty under that model. A deterministic filtered sample may contain related questions. The 640 variants share scores and are a sensitivity analysis. The event concerns the combined log probability of a label **and a newline**, conditional on a particular prompt and export. Counting label logits alone would remove the paired second step.

区间采用二项模型下的双侧精确区间，以题为单位。固定题库可能含有相似题。轮转共享分数，不增加独立样本。分数为字母与后续换行的联合对数概率，单看字母分数没有后一步的配对交互。

## Reproduce · 复算

```sh
python reproduce.py
```

[Raw per-edge scores and plan](evidence/calibration-int8.jsonl) · [Validation](veritas/calibration_audit.py) · [Independent integer enumeration](proof_case.py) · [Rotation analysis](veritas/calibration_report.py)

The archive SHA-256 (LF) is `31d71cb037364f82d5831ca93209b0323c0fc276bb51c73e41c045b7b8973928`. Each of the 200 records has one prefill, 45 distinct pairs and one repeated first pair. The first edge and cache checks passed in all cases. The audit tests 189,000 reconstructed matching outcomes. Only the 9,400 model calls were executed. No labels, question text or user paths are required for offline replay.

For new inference, use the [pinned dataset](HELDOUT.md) and [model revision](https://huggingface.co/onnx-community/Qwen2.5-0.5B-Instruct/tree/22942cb7d7ba4cc81bb4673549ca4d4614469b5e). Place tokenizer.json and model_quantized.onnx directly in the model directory. The first JSONL record pins artifact hashes and runtime versions. Install those versions and DuckDB 2.0.1 in an isolated environment. Use a new output directory for each process.

```sh
python -m veritas.calibration --source test-00000-of-00001.parquet --root models
python -m veritas.calibration --source test-00000-of-00001.parquet --root models --name qwen --output new-int8
python -m veritas.calibration_audit new-int8
```

Windows, i9-13900H, five CPU threads. All 200 prompts passed token checks (48–670 tokens). Total within-item time 1,555.858 s, median 7.572 s, nearest-rank p95 9.407 s. Includes checks and repeated calls. Excludes setup and disk writes. Other applications shared the machine. Process IDs and timings change on a new run.

离线复算无需模型或题目。新测量需指定版本的数据与模型。每题一次预填充、45 次配对、一次重复，共执行 9,400 次调用。189,000 个调度结果来自分数重组。200 题分词、首对重复和缓存检查均通过。计时包含重复调用与校验，排除启动及写盘，同机还有其他程序运行。

## Nearby work · 相关工作

Reviewed 2026-12-27. [MarginGate](https://arxiv.org/abs/2605.30218) studies margin-triggered verification during decoding. [Kasa et al., B.22](https://arxiv.org/html/2610.09111v1) evaluate low-margin recomputation. [LLM-42](https://arxiv.org/abs/2601.17768) examines verified speculation and [CoRun](https://arxiv.org/abs/2608.14376) padding for deterministic inference. These works motivate real reference and cost comparisons. Our present question concerns one candidate under all legal pairings of a measured table. Search remains incomplete. We make no priority claim for margin gating.

已有研究覆盖边距触发验证、低边距重算、推测验证和填充。这里限定为实测配对表上指定候选的最差结果。文献核查仍在继续。
