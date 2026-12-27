# Which rival can actually coexist with the winner? · 哪些对手能同时出现？

Run `python reproduce.py` from the repository root. This section uses synthetic integer scores for every fixed-order group. The [1,000-item protocol](EVALUATION.md) is unchanged. See [implementation](veritas/batch_guard.py), [oracle](proof_case.py) and [inputs](evidence/claim.json).

在仓库根目录运行 `python reproduce.py`。本节使用合成整数分数，每个子集按编号升序固定一次。千题实验仍按之前冻结的两人配对方案运行。

| Candidates K | Group size B | All scored groups | Partitions | External groups per target | Maximum retained | Disjoint queries checked |
|---:|---:|---:|---:|---:|---:|---:|
| 10 | 2 | 45 | 945 | 36 | 3 | 90 |
| 9 | 3 | 84 | 280 | 56 | 10 | 252 |
| 12 | 4 | 495 | 5,775 | 330 | 35 | 1,980 |

For each target, the full table and retained groups returned identical best external rival scores for every choice of companions. All 31 target margins and attaining partitions matched exhaustive enumeration. The counts describe the retained index after preprocessing. They exclude the original score table and construction workspace. The prototype trades a sort and exact linear algebra for fewer candidate groups at query time. No wall-clock or inference savings are established.

每个目标的全部搭档组合都做了外部对手最大分对照，三组共 2,322 次完全相符。另枚举 7,000 个完整划分，31 个目标的最差领先值和返回见证均通过。表中压缩是预处理后保留的外部索引条数，未计原表和构建时内存。仍要取得全部组的分数，还要排序和精确消元。未测得运行时间或模型调用量下降。

## Why all pairs can miss a loss · 为何测遍每一对仍会漏检

Consider six candidates. Candidate 0 scores −2 except with 5, when it scores −4. Candidate 1 scores −3 only with 2. Every remaining score is −5. The five schedules below use all fifteen edges. The sixth combines disjoint edges observed in different rounds.

| Partition / 划分 | Lead of 0 / 领先值 |
|---|---:|
| 05, 14, 23 | 1 |
| 04, 12, 35 | 1 |
| 03, 15, 24 | 3 |
| 02, 13, 45 | 3 |
| 01, 25, 34 | 3 |
| **05, 12, 34** | **−1** |

候选 0 通常得 −2，遇 5 时为 −4。候选 1 遇 2 时得 −3，其他未指定的分数均为 −5。前五轮遍历全部 15 对，却只有把 05 和 12 放在同一轮才会看见 0 落败。

## Reduction and proof · 归约与证明

Remove the designated target. Give each remaining size-B group the highest member score as its weight. When the target is placed with B−1 companions, a competing group must exclude those companions. Every such group can coexist with the target group because the remaining count is a multiple of B, and all groups are legal. The strongest rival is the better of a companion and the best disjoint external group. If K equals B, only companions compete.

删除指定目标，外部每个 B 元组取成员最高分为权重。目标选定 B−1 个搭档后，只要外部组避开这些搭档，剩余人数就是 B 的整数倍，总能完成划分。取同组对手和可行外部对手中的较大者，与目标分相减。遍历目标所在组取最小值，保留该组、外部组并依序补齐余下候选，即得完整见证。K 等于 B 时只需同组比较。

**Prior work, checked 2026-12-27.** This is the max-weight representative-family problem in [Fomin et al., Definition 3.2 and Theorem 3.7](https://sites.cs.ucsb.edu/~daniello/papers/efficientRepSetJ.pdf). Use a uniform matroid of rank 2B−1 for K ≥ 2B, with p = B and q = B−1. Signed weights may be shifted to nonnegative integers without changing their order. The theorem already supplies the size bound $D=\binom{2B-1}{B}$. In particular the three-edge bound for pairs follows from that result. Our test concerns decision margins and explicit partition witnesses under fixed batch scores.

已有加权代表集定理给出上限。K 至少为 2B 时，在目标以外的顶点上采用秩 2B−1 的均匀拟阵。外部组大小为 B，需排除 B−1 个搭档。权重统一平移不改变次序。两人批次的三条边上限也是已有结论的特例。

**Direct construction.** For an external group C define $P_C(x)=\prod_{v\in C}(x-v)$. For the companion labels $y_1,\ldots,y_{B-1}$, the product $\prod_j P_C(y_j)$ is nonzero exactly for disjoint groups. It is symmetric in the companion variables and has degree at most B in each. Coefficients of monomials with permuted exponents coincide. Store one coefficient per nondecreasing exponent tuple from 0 through B, giving D coordinates.

Process groups in descending weight order. Keep a group precisely when its coefficient vector extends the rational span of the earlier vectors. For any discarded group and companion query with nonzero evaluation, at least one earlier retained vector must also have nonzero evaluation by linearity. Its weight is at least as large. Thus the first disjoint retained group is optimal. The Python implementation uses exact integer operations and removes common factors during elimination.

外部组 C 的多项式以每个成员编号为根。将所有搭档编号代入并把结果相乘，非零恰好表示两组不相交。由于乘积关于搭档变量对称，每个变量次数至多 B，每组排列等价的单项式只需保留一个系数。按权重从大到小扫描，只有系数向量线性独立时才保留。若舍弃向量在某个查询上取值非零，线性表示中至少一个先前保留的向量在此处也非零且权重不低。故按序找到的首个不相交代表就是最优外部对手。

## Limits · 边界

The input alone contains $\binom{K}{B}$ groups. With M external groups, sorting costs O(M log M) comparisons, elimination up to O(MD²) arithmetic operations, and a companion query examines up to D blocks. Exact integer bit costs vary. B is capped at four in this reference. The specialized [pair guard](MATCHING.md) needs only linear scans over the pair table. Repeated groups must keep their scores. Variable order, missing groups, runtime drift and multilayer activation bounds are outside this result.

原始表仍随组合数增长。该参考实现只支持 B 为 2、3、4。两人批次优先用无需排序的专用算法。输入必须完整，且同组跨调度复用时分数固定。未覆盖行序变化、缺组、运行时漂移或多层激活包络。
