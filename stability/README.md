# Decision stability explorer · 决策稳定性复算台

[Open question 62](https://zaki-zzz.github.io/Veritas-Context-Lab/stability/?lang=en&item=62) · [打开第 62 题](https://zaki-zzz.github.io/Veritas-Context-Lab/stability/?lang=zh&item=62) · [合成逐层实验 / Synthetic layers](https://zaki-zzz.github.io/Veritas-Context-Lab/stability/?lang=zh&view=layers&row=2&batch=6)

Open `index.html` in a current browser with the four adjacent JS/CSS files. No server or model is needed. To check the underlying data, use a full checkout and Python 3.10+.

保留同目录的三个 JS 和一个 CSS 文件，双击 `index.html` 即可离线操作。核对原始数据时另需完整仓库和 Python 3.10 以上版本。

## Two experiments · 两个实验

1. **Calibration.** Select INT8, question 62. The leader of AB/CD/EF/GH/IJ loses in zero of nine fixed rounds, yet loses in 135 of 945 matchings. Click a point or focus the map and press an arrow key to inspect all five pairs. Switch to FP32 to inspect the same matching under the other export and its own initial leader. All 45 measured pairs keep their original row order. Each pair's scores are reused across matchings. Uniform matching counts cannot estimate live traffic or model accuracy. [Frequency and denominators](../FREQUENCY.md)
2. **Synthetic layers.** Choose R02 with batch size 6. The 462 subsets containing this row yield 18 distinct sequences of maxima. Select a sequence and step through its realizing batches. All three projections use the same subset. This calculation concerns only the supplied 12-row network. [Layer assumptions](../LAYER-TRACES.md)

1. **校准数据。** INT8 第 62 题中，按 AB/CD/EF/GH/IJ 选出的首选在固定九轮都未落败，在 945 套完整配对中却有 135 套落败。点击图上的点或聚焦后按方向键，查看组成它的五对。切换 FP32 时保留同一套配对，各自按对应的初始首选计算。45 对实测得分保持行序，跨调度复用。均匀枚举不能推断线上流量分布或答题正确率。
2. **合成数据。** 选择 R02 与批大小 6。包含这一行的 462 个子集产生 18 种极值序列。点开一个序列，可逐个查看哪些批次能同时产生三层数值。结论仅适用于给定的 12 行合成网络。

## Verify an export · 核对导出

Choose **Save replay / 导出复算记录**. From the repository root, replace `selection.json` with the saved path. 在仓库根目录运行，文件名换成实际路径。

```sh
python -m veritas.browser_replay --verify selection.json
```

`SELECTION MATCH` means Python checked the payload digest **and** rebuilt the selection from the repository's source archives. Keep a trusted copy of that revision. SHA-256 alone does not establish authorship. Run `python -m veritas.browser_replay` to check all projected inputs. With Node 22 installed, `python -m unittest tests.test_browser_replay` also compares every browser margin and synthetic row/subset result with Python.

界面与分享链接从 1 编号。JSON 中的 `item`、`schedule`、候选和行索引从 0 编号，`qid` 是原数据集标识。配对页以 `gap / unit` 表示所选配对的精确领先值，负数为严格落败，零为平局。合成页保存目标行、批次、三层极值、得分和输入。验证器从仓库档案独立重建所选记录，摘要本身无法证明作者身份。

The UI and URL use one-based positions. JSON uses zero-based indices for items, schedules, candidates and rows. The source question ID is `qid`. Read `gap / unit` as the exact signed lead. Zero denotes a tie. A layer receipt includes the target, input batch, maxima, score and fixture.

## Related work reviewed 2026-12-27 · 查重

[Abbas et al.](https://arxiv.org/html/2611.32848v1) study batch permutations. [Kasa et al., Appendix B.22](https://arxiv.org/html/2610.09111v1) already test low-margin recomputation. [LockStep](https://github.com/u7k4rs6/LockStep) checks engine schedules and replays saved witnesses. [batch-invariant](https://github.com/parag-labs/batch-invariant) addresses numerical reductions. [QONNX](https://github.com/fastmachinelearning/qonnx) represents quantized networks. The synthetic control specifies its own unsigned quantizer and projections.

本页把同一份配对计分表上的九轮覆盖、全部调度与逐个反例放在一起对照。近邻工作已经涉及批次扰动、低边距回退、引擎调度回放与量化表示。本页不主张这些方法首创，也不提供真实大模型任意批大小下的稳定性证明。
