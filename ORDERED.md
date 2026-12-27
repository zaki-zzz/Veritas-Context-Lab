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

## Can changing partners restore agreement? · 换搭档能让两轮一致吗？

Take the set of all winners in each job's 945 forward matchings. If the sets
are disjoint, no choice of partners can reconcile the answers, even when we
choose the two matchings independently. This is an exploratory check of the
same two archives per export. All observed winners here are unique within
their own matching.

| Export | Already agree | Change one job | Must change both | Impossible | Of which, two different singletons |
|---|---:|---:|---:|---:|---:|
| Qwen INT8 | 9 | 10 | 1 | 180 | 55 |
| Qwen FP32 | 200 | 0 | 0 | 0 | 0 |
| SmolLM2 INT8 | 198 | 0 | 0 | 2 | 2 |

Columns 2–5 partition the same 200 questions per row. On Qwen INT8
item 1 the earlier winners were E and J. The later winners were F and G.
On item 166 the adjacent answers were C and J. Both jobs can choose B,
for instance with AC BD EF GH IJ in the earlier job and AB CD EF GI HJ
in the later one. Neither adjacent answer can win the other job.
The commands below use one-based item numbers and output label IDs 0–9 for A–J.

    python -B -m veritas.job_overlap qwen --item 166
    python -B -m veritas.job_overlap qwen

On the 191 changed adjacent answers, replace just the earlier label term
or just the earlier conditional newline term with the corresponding later
term. In 79 cases only the label substitution recovered the later winner.
In 29 only the newline substitution did. In 5 either worked and in 78
neither worked. No hybrid had a top tie. These sums describe arithmetic
on archived terms. No model emitted the hybrids.

同一题的两轮测量分别可以选择任意合法配对。表中依次列出默认就一致、只需
改一轮、必须两轮都改、怎样重配都不能一致的题数。末列是无法一致的子集，
两轮内部各自全票选中不同答案。每行合计 200 题。第 1 题两轮可选集合
分别为 E、J 和 F、G。第 166 题默认选 C 和 J，两边都改配对可以共同选 B。
命令按 1 开始编号，输出用 0 到 9 代表 A 到 J。

在 Qwen INT8 默认改答的 191 题中，用后一轮的一项分数替换前一轮对应项，
仅换字母项能得到新首选的有 79 题，仅换换行项能做到的有 29 题，任换一项
均可的有 5 题，两种单项替换都做不到的有 78 题。这只说明归档分数如何决定
答案。混合分数没有经过模型实测，也无法定位发生差异的算子。

## Four fresh processes on each host · 各四个新进程

[Collection revision](https://github.com/zaki-zzz/Veritas-Context-Lab/tree/cd3668acf02b69839b1acdc039b3d88e10c37648) · [Jobs](https://github.com/zaki-zzz/Veritas-Context-Lab/actions/runs/52124643079) · [Receipt hashes](evidence/adjacent-run.json)

Hold Qwen INT8, 200 calibration inputs and the adjacent pairs fixed.
Start four processes in order D P P D. D leaves the runtime at default.
P sets `session.x64quantprecision` to 1. Each row below costs 5,600 model
calls and eight separate arithmetic probes. Columns count questions.

| Job and raw scores | D vs P twice | D repeat | P repeat | vs Windows calibration | vs ordered forward |
|---|---:|---:|---:|---:|---:|
| [Xeon Platinum 8370C](evidence/adjacent-1.json) | 0 / 0 | 0 | 0 | 78 | 193 |
| [EPYC 9V45](evidence/adjacent-2.json) | 0 / 0 | 0 | 0 | 78 | 193 |

The last two columns apply to each process separately. Both jobs reported
AVX-512 VNNI. In each job every setting and repeat contrast matched at the
letter and newline scores, aligned output digests, prefix and cache. There
were no top ties. Both amplitudes of the isolated integer product agreed
with exact arithmetic each time. A post hoc comparison across the jobs
also matched on every one of these score fields for like process slots.

These runs do not explain the earlier 191 changes. The Linux ordered
archive ran on an EPYC 7763 with different reported flags. The original
Windows process and these Linux jobs also differ in environment and
call sequence. Fixed D P P D order leaves time-dependent effects possible.
The [runtime setting](https://github.com/microsoft/onnxruntime/blob/v1.32.0/include/onnxruntime/core/session/onnxruntime_session_options_config_keys.h)
does not establish which kernel the graph used.

    python -B -m veritas.adjacent_precision verify evidence/adjacent-1.json
    python -B -m veritas.adjacent_precision verify evidence/adjacent-2.json

两个任务均固定同一批 200 道校准题与五组相邻配对，按默认、开启、开启、默认
启动四个独立进程。每个进程相对旧 Windows 校准档改变 78 题，相对较新的
Linux 正向记录改变 193 题。所有同机对照均无分数与摘要差异。追加的跨任务
同序号比较也完全一致。两台机器均报告支持 AVX-512 VNNI，独立矩阵对照没有
偏差。旧档的机器环境、配对调用次数和执行顺序不同。不能归因于具体指令或
算子。未改变千题留出实验、五项比较或所用阈值。
