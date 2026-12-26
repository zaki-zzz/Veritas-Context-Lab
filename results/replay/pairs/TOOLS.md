# Test your scorer · 检查自己的评分器

A two-row call scores two different candidates. Can you regroup the calls without losing the winner? These checks run locally with Python 3.10+ and its standard library, from the repository root. No weights needed. **Both examples intentionally exit 1.** They use Qwen INT8, [register 5](../words/inputs.jsonl), where blue can lose to green.

同一题的候选答案两两合算，换个搭档还能稳居第一吗？从仓库根目录运行，用 Python 3.10 及以上版本的标准库即可。两个命令都用 Qwen INT8 第 5 题实测数据，blue 会输给 green，因此**两个示例都应返回 1**。

~~~sh
python -m veritas.partner_guard results/replay/pairs/grid.json
python -m veritas.pairing results/replay/pairs/ten.json --fail-on-change
~~~

## Check one leader at any even size · 检查任意偶数个候选

The [small input](grid.json) has two equally sized groups. Use an array `reference` of 2n base scores and a `pairs` table with every cross-group pair once. Each row `[i, j, x, y]` gives the two adjustments for one call. Candidate i stays in slot 0 and earns reference[i] + x. Candidate j stays in slot 1 and earns reference[j] + y. Higher is better. Number candidates from zero, with i < n ≤ j. Use zeros for the reference if the table already has total scores. The optional choices and correct label are ignored by this check.

输入 [grid.json](grid.json) 有两组候选，每组 n 个。reference 是 2n 个基础分。pairs 要列齐全部 n² 行，每行 [i, j, x, y]。编号从零开始，i < n ≤ j。第一行候选 i 计基础分加 x，第二行候选 j 计基础分加 y，高分更好。已有总分就把基础分全设为零。这个检查不需要正确标签。

~~~json
{"reference":[0,0,0,0],"pairs":[[0,2,9,1],[0,3,4,0],[1,2,6,2],[1,3,5,1]]}
~~~

Default candidate 0 wins with partners [2,3]. Pair 0 with 3 and 1 with 2 and the lead becomes 4 − 6 = −2. Pass `--candidate 1` to check a different contender. The default is the lowest-index leader under the ascending assignment. The output gives the exact worst gap as a rational string, the strongest rival there and the assignment attaining it. The entry at index i in partners is i's partner. Exit 0 means a strict lead in every assignment. A tie or loss returns 1. Invalid input returns 2.

上例默认按 [2,3] 配对，0 号获胜。改为 [3,2]，0 号最差分差为 4 − 6 = −2。可用 --candidate 1 检查其他候选。默认检查按顺序配对的最高分候选，并列时取编号最小者。gap 是最差分差的精确分数，rival 是此时最强对手，partners[i] 是 i 的搭档。始终独占第一返回 0，有并列或落败返回 1，输入有误返回 2。

**Why the witness is feasible.** Fix a candidate and a partner. A rival can be that partner or either endpoint of a disjoint edge. Any such choice extends to a full assignment because every cross-group pair exists. Keep the strongest disjoint rival per partner column outside the candidate's own row. Only the best two columns are needed since choosing a partner removes one column. The same argument works after transposing the grid for a slot-1 leader. This takes O(n²) score comparisons instead of enumerating n! schedules. Scores are summed exactly as loaded from Python numbers. Decimal JSON fractions are parsed as binary64.

**为何能复现最差分差。** 固定一个候选和搭档后，对手只能是这个搭档，或与这一对没有共同成员的另一对中的任一人。因为表格完整，其余人总能配完。去掉候选所在行，保留每列最强对手。选定搭档会占掉一列，因此只需比较最强的两列。若候选在第二组，就转置查找。比较次数为 O(n²)，省去枚举 n! 个安排。小数先按双精度读入，再精确相加。

## Count outcomes with ten choices · 十个候选的完整统计

[ten.json](ten.json) adds within-group pairs, for 45 total, and requires a zero-based `correct` index. Omit `--fail-on-change` for a descriptive report. With this flag a changing top set returns 1. A persistent tie preserves the top set, while the single-leader check above requires a strict lead. Default mode enumerates all 120 fixed-slot assignments and finds a single exchange that changes the top set if one exists. Add `--all` to allow slot changes over 945 schedules. A schedule always places the smaller index first. All comparisons score only feasible combinations.

[ten.json](ten.json) 包含同组两两配对，合计 45 对，并要求提供从零开始的正确答案编号 correct。去掉 --fail-on-change 可只看报告。添加该参数后，第一名集合发生变化就返回 1。始终并列时集合不变，上面的单候选检查则要求独占第一。默认列举 120 种固定行号的配对，有变化时给出只交换一次搭档的例子。加 --all 可检查允许换行的 945 种方案。每对编号较小的在第一行。

Both tools assume a complete grid of repeatable scores that depend only on each pair. A stateful server, a larger batch, or a different prefix calls for fresh measurements. Neither tool extrapolates to missing pairs.

两个工具都要求分数表完整，同一对的得分可重复且只由该对决定。服务端有额外状态、批量变化或前缀变化时要重新测量。
