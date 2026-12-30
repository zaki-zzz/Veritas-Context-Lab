# Item 415 changed on 2,144 layouts. The totals differ by 160.

[Try it](https://zaki-zzz.github.io/Veritas-Context-Lab/agreement.html#en) · [打开交互复算](https://zaki-zzz.github.io/Veritas-Context-Lab/agreement.html#zh) · [Download the offline HTML](https://raw.githubusercontent.com/zaki-zzz/Veritas-Context-Lab/main/agreement.html)

Start with item 415 and Linux 2. Select B as the first choice. The lower
bound reaches 2,144. On item 272 try A, then add D. The page runs offline.

默认显示第 415 题和 Linux 2。选 B 可还原 2,144 次分歧。再到 272 题先选 A，
观察补上 D 前后下界的变化。下载单页即可离线演示。

[中文](#chinese) · [Raw rerun](evidence/mixed-2.json) · [Original scores](evidence/primary-qwen.jsonl) · [Protocol](SPEC.md#which-partner-counts-recover-the-layout-disagreements)

Run this offline from the repository with Python 3.10 or later.

~~~sh
python -B -m veritas.layout_agreement --item 415
~~~

Take ten options. Each can be scored alone or with exactly one other option.
This gives 9,496 legal layouts. For each layout, ask whether the same label
wins in the original Windows archive and the second Linux run.

| Windows ↓ / Linux 2 → | A wins | B wins | Total |
|---|---:|---:|---:|
| A wins | 0 | 1,152 | 1,152 |
| B wins | 992 | 7,352 | 8,344 |
| Total | 992 | 8,504 | 9,496 |

A wins 160 fewer times in the second run. **None of the original 1,152
A wins survives.** Another 992 layouts switch in the opposite direction.
Counts alone can establish at least 160 disagreements. Alignment finds
1,152 + 992 = 2,144.

## One more field recovers the count

Keep a separate histogram for each partner of B. Among layouts that change,
A loses to B when B is paired with C, D or E. It gains against B when B is
paired with A, I or J. No group has switches in both directions.

| B's partner | A to B | B to A |
|---|---:|---:|
| A | 0 | 764 |
| C | 536 | 0 |
| D | 308 | 0 |
| E | 308 | 0 |
| I | 0 | 76 |
| J | 0 | 152 |
| Other, including B alone | 0 | 0 |

Compare the two histograms **within** each group and add the absolute
changes in A wins. The result is 2,144. B is the only single label that
works here. The calculation recovers a count. It does not identify which
individual layouts changed from the grouped counts alone.

## Check all six selected items

~~~sh
python -B -m veritas.layout_agreement
python -B -m veritas.layout_agreement --json
~~~

Each row compares Windows with the second Linux run. A key of AD means
group by both A's partner and D's partner. A singleton records its own
label. The last column lists all smallest keys.

| Item | Minimum from totals | Same-layout disagreements | Gap | Smallest keys |
|---|---:|---:|---:|---|
| 270 | 152 | 152 | 0 | none needed |
| 271 | 8,800 | 8,800 | 0 | none needed |
| 272 | 5,754 | 5,846 | 92 | AD, AE, DJ, EJ |
| 415 | 160 | 2,144 | 1,984 | B |
| 416 | 1,764 | 1,764 | 0 | none needed |
| 417 | 0 | 0 | 0 | none needed |

The [first Linux run](evidence/mixed-1.json) differed from the Windows
archive on all 9,496 layouts for **each** of the six items. Its possible
winners were disjoint from the originals on every item. The first and
second runs are the original two [split experiments](SPLITS.md). The
later order-control jobs are separate.

## Why the bound works

Treat each exact set of top labels as a category, preserving ties. Let
`a_t` and `b_t` be the counts of category `t` in one group of size
`n`. Even if we could reorder all rows on one side, at most
`sum(min(a_t, b_t))` matches are possible. Pairing up the common counts
attains this maximum. The remaining number,
`n - sum(min(a_t, b_t))`, is a lower bound on the aligned mismatch count.
Equivalently it is half the sum of absolute count differences.

Within any group, an outgoing switch and an incoming switch for the same
category can cancel. Removing rows that agree leaves the count differences
unchanged. The bound reaches the aligned count exactly when no category
both gains and loses in any group. The program checks groups with zero,
one, then more recorded partners, retaining every solution at the first
sufficient size. With all partners recorded, each layout is its own group.
The search for a minimum key is exhaustive on these ten labels. Choosing
it used the aligned data. A key sufficient here may miss changes elsewhere.

The code reconstructs all layouts from stored binary64 score components
using exact sums. Only the source measurements and the three specified
layouts were run directly. These six cases were selected after inspection.
They do not estimate the frequency of disagreement on a population or
the effect of an operating system. [Abbas et al.](https://arxiv.org/abs/2611.32848)
study batch effects in quantized evaluation. Our [earlier comparison](ORDERED.md)
asks whether runs can agree under different pairings. This check holds
each mixed layout fixed across runs.

<a id="chinese"></a>
## 第 415 题为何相差 160 次，却有 2,144 种排法换了首选？

~~~sh
python -B -m veritas.layout_agreement --zh --item 415
~~~

十个选项可以单独打分，也可两两搭配，共有 9,496 种排法。对照 Windows
原始档和第二次 Linux 复测，A 获胜的次数从 1,152 降到 992。逐一对齐
同一种排法后发现，原本选 A 的 1,152 种全部改选 B，另有 992 种从 B
改选 A。两个方向相抵后，单看频数只看得出至少 160 次变化。

**多记一列 B 的搭档就够了。** B 搭配 C、D、E 时，变化只从 A 到 B。
B 搭配 A、I、J 时，变化只从 B 到 A。按搭档分组，逐组计算 A 获胜次数
之差的绝对值再相加，恰好得到 2,144。单独记录另外九个选项中任何一个
的搭档都做不到。分组能还原总数，仍需逐条对齐才能定位具体排法。

六道题各对照两次 Linux 复测，共十二组。第一轮每道题的可选首选集合
都与原档没有交集。第二轮只有两道题需要分组。另一道是第 272 题，
要同时记录两名选项的搭档。上表中的 AD 代表 A、D 各自的搭档。
程序按记录的字母数从少到多尝试，列出全部最小组合，并列首选按完整
集合计数。

这些搭档是看过对齐结果后选出的。全部布局复用已测分数，只有原始测量和
规定的三种布局经过直接执行。六道选例不能用于估计总体发生率或归因于操作系统。
