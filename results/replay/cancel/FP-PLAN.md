# Extend the precision control · 扩展全精度对照

The [first run](https://github.com/zaki-zzz/Veritas-Context-Lab/tree/31d027ab21edf225a706f870b74f33d244873f2e/results/replay/cancel) is complete. The four Qwen FP32 controls had no strict J to S reversals. We have seen both quantized exports on all 68 prompts. This follow-up fills the gap on the same prompts. It adds no independent codes.

Use the same model, schedule, 5 threads and score definitions. Collect prompts 3 through 66 only, 64 prefix calls and 640 full candidate passes. Retain the original four separately. Report J to S reversal prompts, changed top sets, variation of C and digit-row digests, and paired outcomes against quantized Qwen across all 68. Include all nonzero outcomes. The comparison concerns two exports that can also differ in graph implementation.

原实验已经完成，Qwen 的 4 条全精度对照没有严格换序，两个量化模型的全部结果已知。本次只补第 3 至 66 条全精度对照。保持原模型、五线程设置和评分方法，增加 64 次前缀推理与 640 次候选推理。原来 4 条单独保留。报告换序、首选变化、共同项变化、末位输出摘要差异，以及 68 条同提示下与量化版 Qwen 的配对结果。两种导出的计算图实现也可能不同。沿用已有编码。
