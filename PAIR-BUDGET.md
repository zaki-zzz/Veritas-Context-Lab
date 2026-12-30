# When does B lose to C? · B 什么时候会输给 C？

[Try item 79](https://zaki-zzz.github.io/Veritas-Context-Lab/budget.html#en/79/qwen/3) · [从第 79 题开始](https://zaki-zzz.github.io/Veritas-Context-Lab/budget.html#zh/79/qwen/3) · [Download the offline page](budget.html) · [中文说明](#chinese)

On primary item 79 the reference pairs are **AB CD EF GH IJ**. B wins.
You can break any three pairs and rearrange their six choices. B still
wins. Allow four broken pairs and C can overtake B. Try the limits 3, 4
and 5 in the page. The diagrams show one worst case at each limit.

| Maximum original pairs replaced / 最多拆几对 | Layouts / 排法 | B loses / B 落败 | Smallest lead / 最小分差 (nat) |
|---:|---:|---:|---:|
| 0 | 1 | 0 | +0.646271 |
| 2 | 21 | 0 | +0.058112 |
| 3 | 101 | 0 | +0.058002 |
| 4 | 401 | 12 | −0.215146 |
| 5 | 945 | 60 | −0.215146 |

At four, both **AD BE CG FH IJ** and **AF BE CG DH IJ** attain the minimum.
They keep IJ and give B and C the critical partners E and G. The browser
enumerates layouts. The Python solver builds one from the critical pairs.
The same worst lead can have several witnesses. Raising the cap to five
adds 48 losses here without lowering that lead.

### First loss versus worst loss

We revisited the [two archived exports](PRIMARY.md) of Qwen2.5-0.5B-Instruct
on the same 1,000 MMLU-Pro items. The initial winner is the earliest label
with maximum score in the reference layout. Its lead is its own score
minus the strongest rival's. A tie counts as zero, never a loss.

| Minimum replacements needed / 所需最少拆对数 | 0 | 2 | 3 | 4 | No loss / 从未落败 |
|---|---:|---:|---:|---:|---:|
| INT8 first strict loss / 首次落败 | 0 | 409 | 75 | 19 | 497 |
| Of 104 missed by the fixed wheel / 九轮漏检子集 | 0 | 39 | 50 | 15 | 0 |
| INT8 worst attainable lead / 全局最低分差 | 12 | 195 | 417 | 376 | — |
| FP32 first strict loss / 首次落败 | 0 | 0 | 0 | 0 | 1,000 |
| FP32 worst attainable lead / 全局最低分差 | 1,000 | 0 | 0 | 0 | — |

The 20 single switches from the reference jointly visit every
non-reference pair. Even so, they miss **94 of 503** vulnerable items.
The [nine rounds](PRIMARY.md) miss **104 of 503**. The missed sets
overlap on 65 items. Combining both checks still misses those 65.
This compares two different sets of layouts using the same 45 measured
pairs. The checks examine different numbers of layouts.

On [item 6](https://zaki-zzz.github.io/Veritas-Context-Lab/budget.html#en/6/qwen/3)
the first loss needs three replacements, but the minimum lead needs four.
On item 8 there is no strict loss. A change of winner can occur between two
wrong answers. We do not use correctness labels here.

### Why four always suffice

Fix any perfect matching R on an even number K of choices. Assume every
pair is allowed and each endpoint's score depends only on that pair in
its recorded orientation. Take a layout attaining the lowest lead. Keep
the target's edge and the strongest rival's edge. They coincide or are
disjoint. To install an edge, join its endpoints and pair their former
partners together. Installing the second required edge leaves the first
in place. This takes at most two switches and removes at most four
original pairs. Both critical scores survive. A still stronger rival
would contradict the definition of the global minimum.

With a limit on replacements, the exact cost of forcing those edges is
the number of distinct original pairs touched by the required **new**
edges. Each touched original pair must break. The construction leaves
every untouched pair alone, so the lower bound is attained.

The [solver](veritas/pair_budget.py) scans each possible rival edge xy.
If the target t belongs to it, the partner is forced. Otherwise a partner
j for t must avoid x and y. Only the original mates of t, x and y can
reduce the cost relative to a fresh partner. Check those three and the
three partners giving t its lowest scores. At most two of the latter
are forbidden. Any omitted partner has ordinary cost and cannot improve
on the cheapest compatible score. Taking the minimum over these candidates
is exact at every budget. Each edge needs constant comparisons after
sorting the target scores, for O(K²) comparisons in total.
This counts comparisons on stored scores, not inference calls.

**Boundary.** Holding everyone's original row fixed can rule out the
construction. Number eight choices 1 through 8. Start with 13 25 47 68
and require 1, 2, 4 and 6 to stay first in increasing pairs. Give choice
1 score 2 except on 18 where it gets 0. All other scores are 1.
Only 18 23 45 67 reverses the lead. Reaching it requires three switches
within these rows. The [test](tests/test_pair_budget.py) checks this by
enumeration. The [fixed-row study](ROW-EXCHANGES.md) also allows a
different starting layout for each comparison.

### Replay and related work

~~~sh
python -B -m veritas.pair_budget --item 79
python -B -m veritas.pair_budget --model fp --item 79 --json
python -B -m unittest discover -s tests -p "test_*budget*.py"
python -B reproduce.py
~~~

Use Python 3.10+ and the standard library. With Node installed the tests
also compare browser enumeration against the solver on all 2,000 records.
The browser compares integers scaled to a common denominator. The inputs
are exact sums of the stored log probabilities for the answer letter and
its following newline. Only the display rounds. The smaller label always
comes first, so changing partners can change batch position.

Reviewed 31 December 2026. [Cioabă, Royle and Tan](https://bpb-us-w2.wpmucdn.com/sites.udel.edu/dist/d/5653/files/2020/06/FlipGraphPerfectMatchings.pdf)
describe the standard switch on perfect matchings.
[Recoverable robust assignment](https://arxiv.org/abs/2010.11456)
uses common edges to constrain two assignments with additive costs.
[Abbas et al.](https://arxiv.org/abs/2611.32848) investigate measurement
effects including batch composition. Here one reference is fixed and
two endpoint scores determine the objective. This post hoc comparison
describes the archived tables. It establishes no priority, model accuracy
gain, causal mechanism or inference speedup.

<a id="chinese"></a>
## 从原来的五对出发

第 79 题最初把十个选项分为 AB、CD、EF、GH、IJ，B 得分最高。最多拆三对，
共有 101 种合法排法，B 全胜。最多拆四对，401 种排法中 C 有 12 次反超。
放开到五对，落败次数增至 60 次，但最差分差没有进一步降低。浏览器和
命令行有时展示不同的等优排法。只要保留 BE 与 CG，就能保住这两个关键分数。

**为什么只查一次交换会漏掉 94 题？** 从五对中选两对，有十种选法，每次都能
用另外两种方式重组。20 种交换已经看过每条新边，却未必让两个关键分数同时
出现。固定九轮另漏掉 104 题，两种检查都漏掉 65 题。它们复用同一张分数表，
比较的排法数量不同。把“能否落败”和“最坏能差多少”分开看。第 6 题拆三对
就会落败，拆四对才达到最差。第 8 题无论怎么配都不会落败。

**四对为什么够用？** 在全局最差的排法中，只保留首选所在的配对和最强
对手所在的配对。若两人同组，只需一对。每装入一对，把各自原搭档重新
配在一起。两次操作最多拆四对，并且保留关键分数。如果另有更强对手，
原来的分差就不会是全局最低。被新边触及的原配对必须拆掉，其他配对都可保留。

具体求解时，逐条检查对手可能所在的边。若首选不在这条边上，首选的搭档不能
占用这条边的端点。能少拆原配对的搭档只可能是首选或这两个端点的原搭档。
其他搭档只需看使首选得分最低的前三个，其中至多两个不可用。每条边比较常数次，
总比较量为 O(K²)。这个结论要求任意两人都能搭配。若固定所有选项的批内行位，
上文八选项反例需要三次交换。

命令行用第一条命令复算第 79 题。页面和程序复用同一批公开归档，按存储值
精确相加后比较。每对小编号始终在前，换搭档也可能换行位。结果说明分数次序
可以变化，不能判断准确率升降、部署速度或具体算子的因果作用。
