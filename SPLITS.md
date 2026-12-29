# All 945 pairings agree. Splitting DE changes the answer.

[中文](#chinese) · [Frozen primary study](PRIMARY.md) · [Input and protocol](SPEC.md#what-if-just-one-pair-runs-separately--拆一对的复核) · [Algorithm](veritas/split_guard.py) · [Independent enumeration](veritas/split_replay.py)

Try the two examples with Python 3.10+ from a checkout. These commands read the stored scores offline.

~~~sh
python -B -m veritas.split_guard --item 271
python -B -m veritas.split_guard --item 416
python -B -m veritas.split_guard --model qwen
python -B -m veritas.split_guard --model fp
~~~

On primary INT8 item 271, **A** wins for every pairing. It also wins if every letter runs alone. Score A with J but let D and E each run alone and **E** wins. The same change switches item 416 from **J** to **D**. A and J keep the exact scores they had together. We selected this common split after seeing both results.

| One-based row | All single | Worst of 945 pairings | AJ BC DE FG HI | AJ BC D E FG HI |
|---|---:|---:|---:|---:|
| 271 · A | +0.027287 | +0.077793 | +0.307674 | −0.245497 |
| 416 · J | +0.018856 | +0.029904 | +0.271218 | −0.009617 |

Entries are the initial winner's lead over the strongest other letter in nats. The initial layout is AB CD EF GH IJ. A negative lead is a strict loss. Both examples escape all five single-pair splits of that initial layout. The other pairs matter.

## Scope and comparison

For each of the same 1,000 filtered MMLU-Pro questions per Qwen2.5-0.5B-Instruct export, reuse the ten single calls and 45 two-row calls, smaller label first. A block keeps its two-term log score wherever it appears. Test all ways to group the ten labels into blocks of size one or two. Keep the two stored binary64 terms exact before addition. Individual answers, text and labels from the answer key are unnecessary.

| Pairs per layout | Singles | Layouts per question | INT8 questions with a strict loss | FP32 |
|---:|---:|---:|---:|---:|
| 0 | 10 | 1 | 156 | 0 |
| 1 | 8 | 45 | 414 | 0 |
| 2 | 6 | 630 | 507 | 0 |
| 3 | 4 | 3,150 | 507 | 0 |
| 4 | 2 | 4,725 | 507 | 0 |
| 5 | 0 | 945 | 503 | 0 |

The union of both pure layouts catches **505 of 507** INT8 losses. Allowing mixtures reduces the minimum lead on **185** questions, with only **two** new strict losses. FP32 shows neither effect. No layout tied the initial winner with its strongest rival. Counts across rows overlap. The 18,992,000 question–layout comparisons reuse the same 2,000 score tables. The statistical unit remains the question.

## Why the middle three rows coincide

Fix an even number K ≥ 6 and a target. A worst lead depends only on its block and the block of a strongest rival. Preserve those blocks. They require at most two pairs and two singles. Any shape with at least two of each has enough space. Fill all remaining labels arbitrarily to the desired shape. The two scores survive, and improving the rival further would contradict minimality. Thus every such shape attains the global worst lead. The counts of losing layouts can still differ.

For each ordered external pair, only two target partners are excluded. Keep the three lowest paired scores of the target to find the worst compatible one. Also consider the target and rival paired together, either one alone, and both alone. Retain a minimum per required count of pairs and singles. Complete the best fitting witness at each pair count. The [solver](veritas/split_guard.py) uses O(K²) comparisons, including the input scan, and outputs O(K²) labels. An independent integer oracle enumerates involutions, representing singletons by fixed points. It checks all six extrema and their witnesses on each question.

## What a replay can establish

This is a post hoc check on a fixed table. [Abbas et al.](https://arxiv.org/html/2611.32848v1) examine batch layouts including scoring options individually. [vLLM](https://docs.vllm.ai/en/latest/features/batch_invariance/) describes inference kernels for reproducible outputs. Here we ask exactly which lead can be attained by mixing measured blocks. A new prefill, machine, row order or execution history could change those blocks. [The two-job procedure](.github/workflows/mixed-layouts.yml) checks the two selected cases and their four immediate neighbors with new model calls. Keep that small, selected comparison separate from the archived count. Neither study estimates production frequency, accuracy or latency.

<a id="chinese"></a>
## 945 套配对都选 A，为什么只拆一对就变了？

在 INT8 主轮第 271 题里，所有配对和全单条都选 A。固定 AJ、BC、FG、HI，只把 DE 改成 D、E 分别计算，A 的分数保持不变，E 从落后 0.307674 变成领先 0.245497。第 416 题按同样的方法拆开，J 被 D 超过。这套共同示例是看到结果后挑选的。若只从初始的 AB、CD、EF、GH、IJ 中拆任意一对，两题都查不出来。

**同一批题，检查范围有何影响？** 逐题固定初始首选，把它与最高分的其他选项比较。全配对时有 503 题能严格落败，再查全单条后共 505 题。允许混合后有 185 题的最差领先值继续下降，其中两题新增严格落败，共 507 题。FP32 对照未观察到这两种变化。每题的 9,496 套排法都复用同一份分数。上表各行的题目有重叠，不能相加。首选翻转不代表答错了。

**为什么中间三行一样？** 决定最差领先值只需要保留首选和最强对手各自所在的组。最多占两对、两个单项。只要这两项容量都够，剩下的选项总能补齐。因此恰好有两对、三对、四对时，每题得到的最差值都一样。具体有多少套排法会落败，仍可能不同。

程序对每个对手组合最多排除首选的两名搭档，保留首选得分最低的三名搭档即可找到相容的最差搭档。单项、直接配对等情况另计。比较次数为 O(K²)。独立程序枚举所有排法，逐题核对最差值及达到它的排法。页首命令可直接复算。

本表是对公开分数的事后分析。原始调用中测过的单项或配对在不同排法中使用同一分数。[另行实测](.github/workflows/mixed-layouts.yml)固定两道反例和各自相邻题，重新计算前缀并运行指定布局。两类证据分别记录。

## Two fresh Linux jobs · 两次独立 Linux 复测

**Neither job repeated the full hidden-loss result on either selected item.** In the second job, splitting DE still changed the winner of item 416 from J to D. However, running all ten letters alone also chose D. Even the pure pairs could already defeat J.

[Workflow and logs](https://github.com/zaki-zzz/Veritas-Context-Lab/actions/runs/52479571373) · [First receipt](evidence/mixed-1.json) · [Second receipt](evidence/mixed-2.json) · [Recheck](veritas/split_receipts.py)

Run `python -B -m veritas.split_receipts` with the standard library. Each lane ran its own full table plus two executions of each layout P (AJ BC DE FG HI), M (AJ BC D E FG HI) and S (all singles) per item. Every execution started with its own prefill. **Read each cell as P / M / S** even though the actual execution orders were PMSSMP and SMPPMS. Both repetitions agreed. Signed minima refer to the adjacent winner within each job.

| Job | Item | Adjacent | P / M / S | Worst pure pairing | Worst mixed |
|---|---:|---|---|---:|---:|
| 1 | 270 | J | J / J / J | +1.518210 | +1.518210 |
| 1 | **271** | I | I / I / I | +2.145858 | +2.145858 |
| 1 | 272 | I | I / I / I | +3.402039 | +3.402039 |
| 1 | 415 | G | G / G / G | −0.081153 | −0.081153 |
| 1 | **416** | I | I / I / I | +0.828960 | +0.828960 |
| 1 | 417 | J | J / J / J | −0.352108 | −0.352108 |
| 2 | 270 | B | B / B / B | +0.490724 | +0.490724 |
| 2 | **271** | E | E / E / E | +0.619355 | +0.619355 |
| 2 | 272 | D | E / A / A | −1.153304 | −1.153304 |
| 2 | 415 | A | B / B / B | −0.853226 | −0.853226 |
| 2 | **416** | J | J / D / D | −0.089707 | −0.136756 |
| 2 | 417 | B | B / B / B | +0.301196 | +0.301196 |

- **Within each job** all 36 direct layouts matched the job's own table, including every prefix, cache, label term, newline term, continuation logit digest and winner. No top ties in any enumerated layout. The repeated pair matched on all six rows.
- **Compared with the Windows archive** both jobs differed on all six prefixes and caches, all 60 label terms and all 600 conditional scores and corresponding digests per job. Adjacent winners differed on 6/6 and 2/6 rows respectively. The tables have matching input token commitments. The jobs differed in host and order. These records cannot isolate the reason.

The two jobs used [the same frozen source](https://github.com/zaki-zzz/Veritas-Context-Lab/tree/af9ba5a1e8991ffc926b234da1833834585310c6), with 630 model calls each. Rows 270, 272, 415 and 417 were the immediate neighbors of the two cases. This is a targeted reproducibility check. The [follow-up](.github/workflows/mixed-order.yml) runs both orders twice on each runner.

**原来两道题的完整现象在这两次复测中都没有重现。** 第二次运行第 416 题从 J 变为 D，但全单条本来就选 D，纯配对中也已有 J 落败的组合。表中按纯配对示例、拆开 DE、全单条顺序列出首选。最差值取该次进程自己的相邻配对首选作为基准，全部 945 套纯配对和其余混合布局分别枚举。

每次运行均取原来两道题和前后邻题，共六道。每道重新取得完整分数表，再重新计算六个布局。两组各 630 次模型调用。和各自进程的分数表相比，所有实际布局的输出摘要都相符。和历史档相比，两次的相邻配对首选分别有 6 题和 2 题发生变化。机器与顺序同时变化，不能据此判断是哪一项造成差异。

<a id="within-job-check"></a>
## Can the order alone reproduce the difference? · 同一台机器换顺序

**All 12 processes agreed on the six initial winners. None reproduced the full hidden loss on 271 or 416.** Each chose E on 271 for all three executed layouts. Each chose J on 416 with DE together and D with DE split. The all-single layout also chose D. Thus the direct change reproduced on 416, while the stronger condition failed.

[Three jobs](https://github.com/zaki-zzz/Veritas-Context-Lab/actions/runs/52480781799) · [Pinned code](https://github.com/zaki-zzz/Veritas-Context-Lab/tree/f50cd52b9476f58d6cff83b272b12984106c4147) · [First two jobs in the browser](https://zaki-zzz.github.io/Veritas-Context-Lab/split.html#en)

Use `python -B -m veritas.split_archive` for the three additional checks or `python reproduce.py` for the repository comparison. The [illustration](split.html) uses the two earlier jobs and the historical archive. The new runs are tabulated here separately.

| Receipt | Reported CPU | Order | Model calls | Adjacent winners in ascending item order |
|---|---|---|---:|---|
| [Linux 1](evidence/mixed-order-1.json) | AMD EPYC 9V74 | ABBA | 2,520 | B E D A J B |
| [Linux 2](evidence/mixed-order-2.json) | Intel Xeon Platinum 8573C | BAAB | 2,520 | B E D A J B |
| [Windows](evidence/mixed-order-3.json) | AMD EPYC 9V74 | ABBA | 2,520 | B E D A J B |

A visits 270, 271, 272, 415, 416, 417 with PMSSMP. B visits the same questions in reverse with SMPPMS. A fresh process runs each letter. Compare slots 0–1 and 3–2 across orders, 0–3 and 1–2 within orders. On each runner, all four comparisons matched on prefixes, caches, score terms, output digests, adjacent winners and the two occurrences of each layout. All 432 direct executions matched the corresponding fresh tables. P and M disagreed only on 272 and 416. The six selected questions remain the same across all runs.

**Cross-job check after collection.** Align the first A process in each job. Both Linux tables match completely. Comparing Windows to either Linux job, all prefixes, caches, 60 label scores and 600 continuation logit digests match. Two of 600 conditional scores differ by one binary64 step (2⁻⁵²) on item 416. The [scoring code](veritas/cancel_run.py) computes log probabilities from logits. The recorded differences do not identify a library, kernel or CPU instruction as their cause.

| Pair · label | Linux | Windows |
|---|---:|---:|
| FJ · J | −1.2381462044592666 | −1.2381462044592668 |
| AE · E | −1.0131516186878944 | −1.0131516186878946 |

The two sequences change item order and layout order together. We saw no order effect in these checks. This leaves the difference between the original Windows archive and the first Linux jobs unexplained. The jobs used public hosted runners. The original computer was not one of those runners.

**12 个追加进程都没有重现第 271 和 416 题的完整反例。** 三组各开四个进程，分别以正反顺序执行两次。每个进程在第 271 题的三种实测布局都选 E。第 416 题从 J 改选 D，但全单条也选 D。所谓“只在混合时才落败”仍只在原始档里成立。

按题号、布局名称及第几次执行对齐，在每个作业内，换序与重复对照都未见差异。三组共 7,560 次模型调用，432 套重新计算前缀的实测布局全部吻合各自的分数表。追加比较各组的首个 A 进程，两组 Linux 逐项相同。Windows 与 Linux 的输出摘要相同，但 600 个条件分数有两个相差一个浮点间隔。两处都在第 416 题，首选不变。云端 Windows 运行器与原始采集电脑不同。现有结果不足以把差异归因于某个算子或操作系统。
