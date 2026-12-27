# Does swapping two rows expose a loss? · 把两行对调会漏掉反转吗？

```sh
python -B -m veritas.orientation demo
```

The demo uses two **synthetic** ten-choice examples. These illustrate the
algorithm. Model measurements require a complete score archive.

| Example | Lower ID first, 945 schedules | Either order, 30,240 schedules |
|---|---:|---:|
| Reversal on JA | +3 | −7/2 |
| Coupled scores on AB | +1 | +1/4 |

Read each number as the smallest lead of the original adjacent winner over
its strongest rival. A strictly negative value has a losing schedule.
In the first example only the order JA can make A lose. The witness pairs
J with A and pairs off the remaining eight choices.

In the second example the observed conditional scores for (A, B) are
(−2, −3) or (−0.25, −0.5), aligned to candidate IDs. Both prefixes have equal
scores. Combining A's −2 with B's −0.5 invents a loss. They came from
different calls. The two attainable leads in this pair are 1 and 1/4.

上面是两个合成例子。第一例中，固定小编号在前时 A 的最坏领先值为 3。
允许 JA 后，A 可以落后 3.5。第二例中，AB 的两个方向都让 A 领先。
若把一次调用中 A 的低分和另一次调用中 B 的高分拼到一起，就会虚构一次反转。

## A single-target certificate · 单一首选的精确界

`veritas.matching_guard.certify_ordered` takes all K(K−1) rows
`[first, second, conditional_first, conditional_second]` in physical
batch order. The reference target is fixed using AB, CD, EF, GH, IJ
with the smaller index first. Each score is the exact sum of the stored
reference and conditional numbers. The witness uses ordered pairs.

Fix an ordered edge through the target. Its partner's score is now fixed.
Every other rival must lie on an edge avoiding both endpoints. Conversely,
every such edge extends with the target edge to a full matching because
the unused vertex set has even size and is complete. Find the strongest
rival endpoint avoiding the target. Only its two endpoints can disqualify
that choice when the target takes a partner. Precompute a backup excluding
each endpoint in turn. Compare the best eligible rival and the actual
partner for each orientation through the target. This takes at most three
table scans plus a scan for the target, O(K²) exact score operations.
This does not include inference or the independent enumeration check.

固定首选的一条有向边后，搭档的分数也固定。其余对手只能来自不相交的边。
任意一条这样的边都能和首选边一起补齐完美匹配。先求避开首选的最高分对手，
再分别排除该边的两个端点各求一个备用值。遍历首选每个方向的搭档后得到精确
最坏值及可执行行序。二次复杂度只描述已测表上的求解，不含推理和穷举校验。

## Measuring both directions · 实测规程

[Protocol and prior work](SPEC.md) · [Workflow](.github/workflows/ordered-pairs.yml).
The two row orders are measured from the same prefix and duplicated cache.
Each block stores smaller ID first, swapping the reverse logits back to
their owners before scoring. Conditional score and full-logit digest
changes count a pair once if either endpoint changes. The verifier evaluates
all matchings and orientation choices, counting exact equalities by
multiplicity. It rejects incompatible inputs, cache changes or incomplete
blocks. Zero margins are separate from strict losses.

Download a single completed workflow artifact. Substitute its model name
(`qwen`, `fp` or `smol`) below. The selected item's witness is zero based.

```sh
python -B -m veritas.orientation verify ordered.jsonl --model qwen --item 1
```

复算单份回执时，用对应的模型名替换命令中的 qwen。每题两次测量共用前缀，
交换后的输出先还原到原候选名下，再算分数。逐对分别统计得分变化和完整输出
摘要变化，任何一端变化都按一对计。按实测分数组合调度，假设各对之间互不
影响。同一题的 30,240 种调度共享测量值，不能当成独立样本。
