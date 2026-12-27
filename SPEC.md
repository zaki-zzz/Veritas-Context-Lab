# Decision stability · 批次决策稳定性

For even K ≥ 2, one target and exactly one measured score pair per edge i < j, return the minimum target lead over perfect matchings and one attaining matching. A lead of zero is a tie. A strict certificate requires a positive minimum. Add the reference and conditional components as exact values of the stored numbers. Input order must not change the witness.

偶数 K、一个目标、每个 i < j 恰好一次测量。输出所有完美配对下目标的最小领先值及一个达到它的调度。零差距算并列。分数两部分按存储数值精确相加。打乱输入行不改变见证。

The archived 5 × 5 fixed-slot experiment has 120 schedules. The extension uses all 45 recorded edges and 945 schedules per item with the smaller index in slot zero. The two rates are distinct. No guarantee extends to an unmeasured orientation, another runtime or B > 2. The comparator enumerates every complete schedule independently. Measure how many strict losses a fixed nine-round rotation misses using the same 45 edges. Compare every returned minimum and witness to exhaustive search.

原固定槽位实验有 120 种调度。扩展使用 45 对实测分数，每题 945 种调度，编号小者占第一槽。两套口径分开报告。只保证已测方向和固定分数表。对照独立穷举，主指标为同样 45 对输入下固定九轮方案漏掉的严格落败案例数，逐题核验最坏分差和见证。

## Release check · 发布检查

[Review rules / 评审规则](AGENTS.md) · [Evidence / 证据](evidence/claim.json)

Run `python reproduce.py` from the repository root with Python 3.10+ and the standard library. This replays a bounded comparison offline. Source review and a fresh run of `python reproduce.py --promote` are required for every public claim.

Python 3.10+ 标准库即可在仓库根目录离线复算。每次公开宣传前须复核原始来源并在对应提交重新执行推广检查。

## Experimental envelope · 实验性包络

`python -m veritas.scale_envelope` shows a counterexample and [the protocol](MATCHING.md) specifies the supported one-layer calculation. A strict gap certifies the given bounds. Overlap means unresolved. Treat data from a new runtime as a separate measurement.

该命令复算一个反例。[方案](MATCHING.md) 限定在单层理想计算。只有严格分离才通过，区间重叠保留为未决。更换运行时另测。

## Held-out study · 留出研究

[Protocol / 方案](HELDOUT.md) · [ID manifest / 编号清单](evidence/mmlu-pro.tsv)

Lock 200 calibration and 1,000 evaluation IDs before inference. Accept exactly ten nonempty distinct choices, nonempty prompts and coherent keys. Remove repeated normalized prompts before ranking with the public seed. Export only split, source ID, category and SHA-256 fingerprints. Verify file hash, split counts, row uniqueness and disjointness during replay. Raw text and labels stay outside this repository.

推理前锁定 200 道校准题和 1,000 道留出题。只保留十项非空且互异、题干非空、答案字段一致的题，按规范化题干去重后用公开种子排序。仅导出分组、编号、类别和摘要。复算检查文件摘要、分组计数及组内组间唯一性。仓库不包含题目正文与答案。

The cohort is an input commitment. A successful replay of its manifest cannot serve as a result on real questions. Keep the empirical comparison on archived synthetic scores separate.

题单只固定输入。清单通过不代表真实题推理完成，与已归档的合成题测量分开报告。
