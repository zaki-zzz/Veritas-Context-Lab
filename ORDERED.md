# Does swapping two rows expose a loss? · 把两行对调会漏掉反转吗？

## Fixed partners, reversed rows · 搭档不变，只换行

[Run and jobs](https://github.com/zaki-zzz/Veritas-Context-Lab/actions/runs/52115579900) · [Collection revision](https://github.com/zaki-zzz/Veritas-Context-Lab/tree/17ad8ea9813cda9ee325857676290f399c1388e8) · [Protocol](SPEC.md)

Changing partners can change the leader. Swapping the two rows of a
fixed pair produced **zero** changes in the aligned logit digests here.
Each row below covers 200 calibration items, 9,000 paired comparisons
and 18,600 model calls. All jobs used ONNX Runtime CPU with five intra-op
threads. The jobs share questions. Their counts are reported separately.

| Export | Logit pairs changed | Score pairs changed | Minima changed | Strict losses | Zero minima | New losses |
|---|---:|---:|---:|---:|---:|---:|
| [Qwen2.5 0.5B INT8](evidence/ordered-qwen.jsonl) | 0 | 0 | 0 | 70 → 70 | 0 → 0 | 0 |
| [Qwen2.5 0.5B FP32](evidence/ordered-fp.jsonl) | 0 | 0 | 0 | 0 → 0 | 0 → 0 | 0 |
| [SmolLM2 360M INT8](evidence/ordered-smol.jsonl) | 0 | 0 | 0 | 51 → 51 | 0 → 0 | 0 |

Arrows compare 945 fixed-order matchings with 30,240 oriented matchings
for the same adjacent leader. An item counts once if any schedule beats
that leader. These are measured finite tables. They say nothing about
untested batches, GPUs or a new forward pass on another machine.

换搭档能使原首选落败。固定搭档只对调两行时，三份导出各 9,000 对的完整
输出摘要及目标分数均未变。每行对应同一批 200 道校准题，各自调用模型
18,600 次。箭头比较 945 种固定行序与 30,240 种可交换行序的配对。
严格落败按题计数，只要有一种调度超过原首选就计一次。零分差另列。
数据只覆盖表中硬件任务和模型，不能据此宣称换行在其他环境总是无影响。

Run one archive offline with Python 3.10+ / 单份离线复算

    python -B -m veritas.orientation verify evidence/ordered-smol.jsonl --model smol --item 1

Use `python reproduce.py` for all three exports and the asymmetric controls.

## Comparing jobs with the row order held fixed · 固定行序后换任务

This **exploratory** check came after the measurements. Match each
[earlier calibration](CALIBRATION.md) record to the lower-ID-first block
of its newer job. The exported model, runtime and tokenizer metadata,
thread count and input commitments agree within each comparison.
The table counts changed winners over the same 945 matchings on the
same 200 items. No first-place ties occurred.

| Export | New job CPU | Prefix and cache changed, items | Adjacent winner changed | Any matching changed, items | Changed matchings / 189,000 |
|---|---|---:|---:|---:|---:|
| Qwen INT8 | AMD EPYC 7763 | 200 | 191 | 197 | 180,268 |
| Qwen FP32 | Intel Xeon Platinum 8573C | 200 | 0 | 0 | 0 |
| SmolLM2 INT8 | AMD EPYC 9V74 | 3 | 2 | 3 | 2,535 |

On SmolLM2 item 86, the adjacent leader stayed A. In the earlier job
645 matchings picked D. In the later job all 945 picked A. On items 99
and 157, all 945 matchings agreed *within* each job, yet the two jobs
gave different winners (A → D, H → G). The prefix and cache digests
already differed on those three items before any pair was scored.

The earlier jobs did not record CPU model. Each newer job ran on one
host. The three rows cannot isolate a processor, kernel or quantization
effect. There are 200 calibration items per row. The 945 matchings per
item reuse 45 observations. Read the `between_jobs` field of
`python reproduce.py` alongside the `ordered_measurements` field.

这项对照在采集后追加。每份旧档只与对应新任务里小编号在前的块比较。
每行是相同的 200 道题。每题的 945 种配对共用 45 个观测。第 86 题在两轮
SmolLM2 默认配对下都选 A，但有 645 种配对从选 D 变成选 A。第 99、157 题
每一轮内部都全票一致，跨轮却分别从 A 变 D、从 H 变 G。这三题的前缀和缓存摘要
在配对前就有差异。Qwen FP32 的 200 题前缀和缓存摘要全部改变，首选依然相同。
旧任务未记录 CPU 型号。不能用这张表推断硬件、算子或量化的因果效应。

## Synthetic controls · 合成对照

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
