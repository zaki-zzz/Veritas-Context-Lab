# All pairs, missed decisions · 测过每一对，仍会漏掉翻转

`python reproduce.py` · Python 3.10+ · [inputs and SHA-256](evidence/claim.json) · [source logs](results/replay/pairs/) · [guard](veritas/matching_guard.py) · [independent oracle](proof_case.py)

## What changes · 实验口径

This retrospective check reuses each recorded pair exactly as oriented, smaller ID in slot zero. The same 80 synthetic items (two questions per register) appear in three exports. The former [fixed-slot analysis](results/replay/pairs/README.md) restricts the graph to a 5 × 5 grid. Here we permit all 45 edges among ten vertices. The reference is the smallest-index leader in (0,1), (2,3), …, (8,9). A strict loss means that another candidate can score higher in at least one legal matching. A tie is unresolved for strict stability.

回顾性复算使用已有分数，每条边按原始方向，编号小者在第一槽。40 张登记表各出两题，三种导出重复使用同样 80 题。原固定槽位有 120 种调度。这里允许十个候选之间的全部 45 条边，按相邻配对取参考首选，同分取最小编号。任一合法调度中被严格超过，记为一次可落败。并列不算严格稳定。

| Export / 导出 | Strict losses / 可落败 | Strictly stable / 严格稳定 | Missed by fixed wheel / 固定轮转漏检 | Extra abstentions from independent ranges / 独立极值额外弃答 |
|---|---:|---:|---:|---:|
| Qwen INT8 | 24 | 56 | 5 | 0 |
| SmolLM2 INT8 | 16 | 64 | 2 | 1 |
| Qwen FP32 | 0 | 80 | 0 | 0 |

The fixed wheel starts at 0 through 9, pairs opposite ends inwards and rotates the last nine entries one step each round. Its nine schedules cover every edge. It missed losses at Qwen 7, 34, 54, 55, 75 and SmolLM2 18, 80. Separately, pinning the first round to the adjacent pairing gives 5! × 2⁵ initial wheels, 640 distinct sets of schedules and 3–12 missed records per set. These are variants of the circle method only. The guard and its witness agree with an independent exhaustive integer calculation for all 240 records (945 schedules each). Both strategies use identical measurements. The exhaustive check is an offline oracle.

固定轮转按 0 至 9 排列，由两端向内配对，每轮固定首位并旋转其余九位。九轮测遍全部边，却漏掉 Qwen 第 7、34、54、55、75 题和 SmolLM2 第 18、80 题。另将首轮固定为相邻配对，枚举 3,840 个起始排列，去重得 640 套轮转，每套漏 3 至 12 条。仅限这种轮转构造。独立整数穷举核验 240 条记录各 945 种调度，最坏差值和返回见证均吻合。双方使用同一批分数，穷举只用于检查。

For a cheaper sufficient test, compare the target's lowest total over its edges with the largest rival total on any edge. Ignoring feasibility forces one extra abstention (SmolLM2 item 23). This is a small observed difference. It supplies no measured wall-clock speedup. No engine restart, larger model or real benchmark was run for this analysis.

简单下界用目标最低分减任意对手最高分，忽略二者能否同时出现。它仅多弃答一次，即 SmolLM2 第 23 题。没有测得服务提速。此处没有重启推理引擎、引入大模型或真实题库。

## Why three scans suffice · 三次扫描的理由

For one target t and partner p, a rival is p itself or an endpoint of an edge avoiding both. Find a highest scoring endpoint on edges avoiding t. Call the edge (a,b). Unless p equals a or b it stays feasible. For those two exceptions precompute the best edge avoiding t and that endpoint. Compare with p in each case, minimize the resulting lead, then pair unused vertices consecutively. An even complete graph always permits this completion. Each computed minimum has a concrete witness. Three linear edge scans, a linear partner scan and linear completion take O(K²) score operations for **one** target with a stored O(K²) table. For K = 2 there is only the partner. Arbitrary forbidden edges, variable row orientations, and history-dependent scores violate the model.

固定目标 t 的搭档 p，最强对手要么是 p，要么在同时避开二者的边上。先求避开 t 的最强端点所在边 (a,b)。只有 p 等于 a 或 b 时这条边会失效，因此分别预计算避开 t 与 a、避开 t 与 b 的最强端点。每次还要比较 p 本人的分数。取最小领先值后，将剩余偶数个顶点依次配对，完整图保证可行。单目标需要 O(K²) 次分数运算和 O(K²) 存储。K = 2 仅比较搭档。禁配边、方向变化和历史依赖需另建模型。

Use `python -m veritas.matching_guard scores.json --candidate 0`. Input has `reference` and `pairs`, each row [i,j,conditional_i,conditional_j] with i < j. For example `{"reference":[0,0],"pairs":[[0,1,1,0]]}`. The output includes an exact gap and matching. Exit 0 means strictly stable, 1 tie or loss, 2 invalid input.

命令使用零起始编号，输入含参考分和所有条件分，输出精确差值和见证。退出码 0 为严格稳定，1 为并列或落败，2 为输入错误。

## A failed shortcut · 单独扫描的反例

Run `python -m veritas.scale_envelope`. Consider nonnegative rows (1,1), (1.5,0), (0,1.75) followed by a sum. In the ideal rational version of [uint8 dynamic quantization](https://onnx.ai/onnx/operators/onnx__DynamicQuantizeLinear.html), the maximum singleton sum is 2. In a shared batch the scale is 1.75/255, and both coordinates of the first row round to 146. The sum becomes 511/255 > 2. A downstream layer can see a larger maximum than any singleton run.

非负向量逐行单独量化再求和，最大值为 2。合批共用 1.75/255 的尺度，首行两项都取整到 146，和为 511/255，大于 2。后续层的极值可以越过所有单样本扫描结果。

For one nonnegative quantizer and one linear projection, a pool maximum M is attainable for B ≥ 2 exactly when the row fits, at least B rows fit and a row attains M. Enumerate distinct eligible maxima. This yields tight per-row intervals under ideal rational rounding. The decision test certifies only strict separation. Overlap remains unresolved. Real kernel arithmetic, signed ranges and subsequent layers require additional bounds.

在单层非负量化与线性投影的理想有理数模型下，B ≥ 2 时可枚举满足三个条件的极值 M，即目标行适配、至少 B 行适配、存在取到 M 的行。区间严格分离才能认证。实际浮点内核、带负值的范围与多层传播需要额外界限。

## Related work · 相关工作

[Quantized evaluation](https://arxiv.org/abs/2611.32848) and [classifier context dependence](https://arxiv.org/abs/2610.09111) motivate the question. [Prefix reuse](https://arxiv.org/abs/2609.04748), [Detent](https://arxiv.org/abs/2611.10611) and [Vosti](https://arxiv.org/abs/2609.38981) treat other paths or engine guarantees. [Appendix B.22](https://arxiv.org/html/2610.09111v1) already evaluates low-margin canonical recomputation. Treat this as a baseline. See the [held-out protocol](HELDOUT.md).

现有文献已实测低边距回退，详见分类器论文附录 B.22。参阅[留出方案](HELDOUT.md)。当前结果的范围是已测分数表上的单题决策，首创性有待全文核查。
