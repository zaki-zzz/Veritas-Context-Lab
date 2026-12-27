# When does a different answer change correctness? · 换了选项，答对了吗？

**104 of 200 INT8 calibration questions could change their top choice. Only 22 could change correctness.** On the other 82, every reachable winner was wrong. The fixed nine rounds missed 10 of those 22 questions.

**INT8 校准集的 200 道题里，104 道可能换首选，22 道可能改变对错。** 另外 82 道无论怎么配对都答错。固定九轮漏掉了 22 道对错可变题中的 10 道。

This exploratory analysis reuses [two score archives](CALIBRATION.md) from Qwen2.5-0.5B-Instruct. It holds the model export, question and option order fixed. It compares schedules to the adjacent pairing AB, CD, EF, GH, IJ. The [1,000-item protocol](EVALUATION.md) stays separate and unchanged.

这是探索性校准分析。固定模型导出、题目与选项次序，把每种方案与相邻配对比较。每题使用同一份固定方向的 45 对得分。没有新增推理，没有读取千题留出成绩，也没有改变留出方案。

## Replay · 复算

**Offline, standard library, Python 3.10+.** From a clean checkout, run

```sh
python -B reproduce.py
```

Read `choice_coverage` in the output. The replay checks all 4,000 option counts against enumeration and checks arithmetic in the [aggregate file](evidence/calibration-correctness.json). For just this comparison, run `python -B -m veritas.choice_coverage`. Neither offline command can establish which option is correct.

**离线核对。** 只需标准库。输出中的 `choice_coverage` 逐项核对 2 个导出 × 200 题 × 10 个选项的胜出次数，并检查汇总算术。仅复算本节可用第二条命令。离线没有答案，无法单独验证真实对错。

**With the answer key.** Download the [pinned MMLU-Pro Parquet](https://huggingface.co/datasets/TIGER-Lab/MMLU-Pro/resolve/b189ec765aa7ed75c8acfea42df31fdae71f97be/data/test-00000-of-00001.parquet) outside this repository. In a Python 3.12 environment install DuckDB 2.0.1 and fsspec 2026.9.0, then supply the path to the downloaded file. DuckDB uses fsspec to query the exact in-memory bytes whose digest was checked. The reader verifies the [file digest and question IDs](HELDOUT.md) before joining only the 200 calibration IDs. No individual answer is printed.

**真实答案核对。** 另取上方锁定版本的原始文件，保存在仓库外。示例假定文件在仓库上一级。DuckDB 通过 fsspec 从内存读取已核验的数据，两个包都需要安装。先核对文件摘要和题号，按编号只关联校准集的 200 题。成功时重新计算两个导出各 13 个字段，不输出逐题答案。

```sh
python -m pip install duckdb==2.0.1 fsspec==2026.9.0
python -B -m veritas.choice_coverage --source ../test-00000-of-00001.parquet
```

[Source-backed check on GitHub / 线上原始数据核验](https://github.com/zaki-zzz/Veritas-Context-Lab/actions/workflows/calibration-keys.yml) · [Implementation / 代码](veritas/choice_coverage.py) · [Synthetic controls / 合成回归](tests/test_choice_coverage.py)

## Results · 结果

| Per question / 逐题 | INT8 | FP32 |
|---|---:|---:|
| Adjacent correct / 初始答对 | 22 | 26 |
| A different winner is possible / 首选可变 | 104 | 0 |
| Correct → wrong is possible / 可由对转错 | 10 | 0 |
| Wrong → correct is possible / 可由错转对 | 12 | 0 |
| Winners vary, always wrong / 仅错转错 | 82 | 0 |
| Missed changes in correctness / 九轮漏掉对错变化 | 10 | 0 |
| Correct with one schedule shared by all 200 items / 同一调度用于全部题的答对数范围 | 19–28 | 26–26 |

Among 200 INT8 questions, the fraction admitting any correctness change was 11% (95% exact interval 7.02–16.18%). The fraction with a change missed by the wheel was 5% (2.42–9.00%). Both FP32 proportions were zero (0–1.83%). The intervals use individual questions as units and are descriptive for this filtered sample. Ten-choice accuracy under adjacent pairing was only 11% for INT8 and 13% for FP32. Extrapolation to stronger models needs new measurements.

以题为统计单位，INT8 对错可变题占 11%，九轮漏掉的对错可变题占总题数的 5%。以上区间为双侧 Clopper–Pearson 95% 区间。分母均为 200。十选一初始正确率仅 11% 和 13%，这些校准结果不足以推断更强模型的表现。

## Why nine rounds can miss a switch · 九轮为何漏检

Let W be the set of options that win at least once. An answer key k can change correctness exactly when k belongs to W and W contains another option. A singleton W is stable for every key. Apply the same test to the winners of the nine rounds **plus the adjacent reference**. For example, if the initial choice is A and all nine rounds select B, every round has changed correctness when A is the key. Checking agreement among the nine rounds alone loses this case.

设 W 为至少赢过一次的选项集合。若标准答案在 W 中且 W 至少还有一个其他选项，则有些方案答对，有些答错。反之，标准答案从未胜出或始终胜出，正确性固定。核对九轮时要把初始相邻配对的首选也放进集合。假设初始选 A，九轮一致选 B，答案为 A，那么每轮都已改变对错。只看九轮之间是否一致会误判。

| Possible winners per item / 每题可胜出的选项数 | 1 | 2 | 3 | 4 | 5 |
|---|---:|---:|---:|---:|---:|
| INT8 questions / 题数 | 96 | 79 | 15 | 8 | 2 |
| FP32 questions / 题数 | 200 | 0 | 0 | 0 | 0 |

For INT8, 79 × 2 + 15 × 3 + 8 × 4 + 2 × 5 gives **245 possible item–key combinations** that permit a change in correctness. The wheel misses 76 of them. It misses at least one reachable winner on 46 questions (23%, 95% exact interval 17.36–29.46%). On 27 of the 46 it misses all changes. On another 19 it detects a change but misses part of the winner set.

INT8 共 245 个“题目与假设答案”组合容许对错变化，九轮漏掉 76 个。这是对全部可能答案的枚举。一道题只对应一个实际答案，真实漏检仍是 10 题。九轮在 46 题中漏掉至少一个可能的首选，其中 27 题完全没检测到变化，另 19 题只发现了部分可达首选。

### Counting and cross-checks · 计数与交叉核对

Fix the edge containing a proposed winner. Its partner must lose. Order endpoints by exact sum of the two stored scores, then by smaller index. On the remaining vertices, keep only edges where both endpoints rank below the proposed winner. Count perfect matchings of that graph via [subset recursion](veritas/loss_frequency.py). Summing over the winner's partners counts each winning schedule exactly once. This count grows exponentially with the number of options. The [quadratic margin guard](MATCHING.md) answers a different question.

固定候选所在的一条边，先要求搭档落败。按两项存储分数的精确和排序，同分取小编号。其余顶点仅保留两端都低于候选的边。用子集递归数完美匹配，再按搭档求和。每种获胜方案只计一次。计数成本随候选数指数增长。另用整数尺度独立穷举所有配对，两种方法逐题逐选项核对，本批最高分并列为零。

Across 189,000 INT8 item–schedule combinations the 31,143 changes in winner split into 1,542 correct to wrong, 3,016 wrong to correct and 26,585 wrong to another wrong answer. Each question recurs 945 times. These combinations are dependent. The counts describe equal weight per schedule. We have no measured production distribution.

INT8 的 31,143 次首选变化中，对转错 1,542 次，错转对 3,016 次，错转另一错误选项 26,585 次。每题重复出现 945 次，这些组合不能当作独立样本。均匀计数仅描述本实验，不代表线上频率。

### Prior work checked 2026-12-27 · 相关工作

[HQQ companion experiments](https://arxiv.org/html/2610.06251v1) distinguish text changes and changes in numerical correctness. [Low-bit decision margins](https://arxiv.org/html/2608.06564v5) compare first-token preferences across precisions. [Quantized small-model evaluations](https://arxiv.org/html/2611.32848v1) measure sensitivity to batch composition. Here we hold the export fixed within each comparison, reconstruct all reachable winners from the measured table, and check which changes nine schedules would miss.

已有研究分别比较文本与数值正确性、跨精度首词元偏好和批次组成敏感性。本次分析固定单份模型导出，在给定实测表内枚举可能胜出的选项，核对九轮的漏检。结果受方向和得分可复用假设限制，无法由此确定实现内部的原因。
