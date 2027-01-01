# Both jobs pick I. When does J win?

[English replay](https://zaki-zzz.github.io/Veritas-Context-Lab/transfer.html?lang=en&item=76) · [中文回放](https://zaki-zzz.github.io/Veritas-Context-Lab/transfer.html?lang=zh&item=76) · [中文说明](#中文)

Open **#76** and choose **Show smallest lead**. With the default pairs
AB CD EF GH IJ, both Qwen2.5-0.5B INT8 jobs pick I. Keep the question
fixed and use AB CE DJ FH GI instead. I stays ahead by 1.3148 in the
first job. In the second job J leads I by 0.0665. All nine fixed rounds
still pick I in the second job. They cover every pair, but none puts
GI and DJ together. Fifteen layouts do, one for each way of pairing
the other six options. Those are exactly the fifteen defeats.

Each cell is a way to partition A–J into five pairs. Each job supplied
45 pairs with the lower index first. The 945 layouts reuse those
observations. Open the integer table to check a difference by hand.
The display rounds to four decimals. Decisions use exact sums of the
stored binary64 values.

## Which labels survive a second measurement?

We revisited [two archived jobs per export](ORDERED.md)
on 2027-01-01. Only keep items where the **first** job's default choice
strictly beat every rival across all layouts. In the second job test that
same choice, even when another choice wins by default.

| Export | Earlier strict / 200 | Same default within that set | Still strict | Strict loss | Tie only | Losses missed by default | Missed with nine extra rounds |
|---|---:|---:|---:|---:|---:|---:|---:|
| Qwen INT8 | 96 | 6 | 3 | 93 | 0 | 3 | 2 |
| Qwen FP32 | 200 | 200 | 200 | 0 | 0 | 0 | 0 |
| SmolLM2 360M INT8 | 148 | 146 | 146 | 2 | 0 | 0 | 0 |

For Qwen INT8, 90 of the 93 losses were already visible on the default
pairs. The other three share a default winner across jobs. Item 104
loses on 465 layouts and is caught by the nine rounds. Items 76 and
179 lose on 15 and 45 layouts and escape those rounds. Items 22, 41
and 117 survive. The viewer includes all six. The exact matching check
missed zero compared with enumeration. Both have the complete tables.

## Why a lower bound can reject a survivor

For fixed choice *a*, write *g(S)* for its smallest lead in table *S*.
The minimum is over both layout and rival. Let *d = T − S* after adding
the reference and conditional scores. Let *l* be the smallest drift of
*a* and *h* the largest drift of any rival.

    g(S) + l − h  ≤  g(S) + g(d)  ≤  g(T)

The first bound permits incompatible pairs. The second enforces
compatibility within the drift table. It can still combine the worst
source layout with an unrelated worst drift. For example, A has score
1 against B and 10 with any other partner. Other options score 0. Only
A's score with C changes, falling by 2. Both actual minima are 1, but
the second bound is 1 − 2 = −1. A nonpositive bound is inconclusive.

Both bounds rejected all three Qwen INT8 survivors and none of the
200 FP32 or 146 SmolLM2 survivors. Both require the new observations.
Directly recomputing the fixed choice's minimum gives the sharper answer.

## Replay

Use Python 3.10+ from a checkout. No downloads or model calls are needed.

```sh
python -m veritas.margin_transfer --model qwen --item 76
python -m veritas.margin_transfer
python reproduce.py
```

The CLI uses zero-based option indices. The page numbers items and
layouts from one. Equally bad layouts can differ. The page selects the
first minimizing layout in lexicographic order. To work offline, keep
`transfer.html`, `transfer.css`, `transfer.js` and `transfer-data.js` together.
[The implementation](veritas/margin_transfer.py) checks each minimum
and witness against all 945 layouts. [Input hashes and totals](evidence/claim.json)
are verified by the final command. [Tests](test_margin_transfer.py)
cover ties, changed winners, incompatible pairs and cancellation.

This is a post hoc comparison on the same 200 calibration questions
across exports. Earlier jobs did not record the CPU model. Differences
do not identify a hardware cause. No correctness labels, additional
inference, timing advantage or new held-out results enter this comparison.
See [the scope and adjacent work](SPEC.md).

## 中文

打开第 76 题，点击“跳到最小分差”。默认配对下，两次运行都选 I。
改成第 29 种配对 AB、CE、DJ、FH、GI，第一次 I 仍领先 1.3148，
第二次 J 反超 0.0665。固定九轮覆盖了所有两两组合，但 GI 和 DJ 从未
出现在同一轮。把这两对放在一起，剩下六个选项恰好有 15 种配法。
这 15 种正是 I 落败的全部情形。

同一批 200 道校准题，每份导出各做两次历史运行。先筛出首次在全部配对中
都严格领先的选项，再固定这个选项去查第二次运行。Qwen INT8 有 96 题
入选，其中 90 题换了默认首选。剩下 6 题里，第 22、41、117 题始终领先，
第 76、104、179 题分别在 15、465、45 种配对下落败。加查九轮只能发现
第 104 题。Qwen FP32 的 200 题全部保持领先，SmolLM2 INT8 的 148 题
中有 146 题保持领先。三组均无最低分差恰为零的入选题。

保守估计只有在下界大于零时才能确认领先。两种估计都没能确认 Qwen INT8
实际仍领先的三题，因为不同的最差情况可能无法在同一配对中出现。直接复算
固定首选的最低分差，并用穷举和具体配对核对，可以区分真正的落败与证据不足。

这是对旧观测的事后复算。每题每次运行的 45 对分数被重复用于 945 种配对。
没有使用标准答案，不能推断正确率变化。早期任务没有记录 CPU 型号，
也无法单独归因于硬件或量化。上方三条命令依次检查第 76 题、全部三组和仓库证据。
