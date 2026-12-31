# Both accuracies stay fixed. Does the paired test?

[Try the two cases](https://zaki-zzz.github.io/Veritas-Context-Lab/threshold.html#en) · [中文](#中文) · [Download the page](threshold.html) · [Source scores](PRIMARY.md)

The FP32 export gets **159** items right, dynamic INT8 gets **134**. The scores of both exports also stay fixed in all 14 subjects. Yet swapping partners in just one subject moves a one-sided paired p-value from **0.050726** to **0.049928**. Neither number gives compelling evidence on its own. The point is how little can separate two nominal decisions.

## Try it without changing any batch slot

Pick the biology example. Each item has ten options. Across the same 1,000 MMLU-Pro items, start with layout 150, `AC BG DE FH IJ`. For the 52 biology items alone, change BG and DE to BE and DG (layout 123). B and D still occupy the first row of their respective pairs. E and G still occupy the second. Both exports use the same grouping. All other items keep layout 150.

| Both exports compared on the same items | Before | After |
|---|---:|---:|
| Both correct | 39 | 40 |
| Correct on FP32 only (b) | 120 | 119 |
| Correct on INT8 only (c) | 95 | 94 |
| Both wrong | 746 | 747 |
| Difference b − c | 25 | 25 |
| Disagreements b + c | 215 | 213 |
| Exact upper tail, displayed rounded | 0.05072616 | 0.04992811 |

The [initial economics example](threshold.html#en) leads to the same two tables. Layout 120 becomes 225 on that subject alone. C and D change slots there. The biology case controls for that difference.

## Count every such change

Start with any of 945 common layouts. Choose one subject and one of ten pairs of groups. There are two ways to reconnect their four endpoints, yielding **264,600 directed changes**. This is a defined collection of comparisons, not a count of independent trials.

| Filter | Directed changes | Cross 5% | Both scores fixed in every subject | Fixed scores and cross 5% | Distinct starts in last count |
|---|---:|---:|---:|---:|---:|
| All | 264,600 | 14,516 | 119,472 | 114 | 20 |
| Keep each option's batch row | 88,200 | 5,049 | 39,676 | 49 | 18 |

Within each row the program selects a qualifying example by the smallest absolute change in b+c, breaking ties by start index, subject name and destination index. Indices start at zero. The slot-preserving analysis followed the first example. **114 of 119,472** equal-score transitions change the decision, about **0.095%**. These cases are rare. For comparison, 749 of 945 common layouts alone give a one-sided value below 0.05.

## Computation and scope

This post hoc check uses the two Qwen2.5-0.5B-Instruct exports from the [primary CPU experiment](PRIMARY.md). Add the stored label and conditional newline scores exactly, keeping the smaller option first inside each pair. The earliest option wins an exact tie. Reuse measured scores across layouts. The source check requires every FP32 winner to be fixed across all layouts for its item. That is why unchanged b−c within a subject implies both subject scores are fixed here.

Under the conditional null of independent, equiprobable directions for discordant outcomes, the one-sided exact McNemar test sums binomial coefficients from b through b+c, divided by two to the power b+c. The program compares the integer numerator times 20 against the denominator. It never rounds before comparing. With no disagreements it returns one. More disagreements at the same positive score gap can move this probability upward. For example, the synthetic pairs (5,0) and (6,1) yield 1/32 and 1/16.

The direction was chosen to check degradation. The doubled smaller tails for the illustrated cases are both above 0.05. These are sensitivity checks on an existing archive. Searching layouts selects the examples. Treating their p-values as confirmatory would ignore selection. This study does not estimate traffic frequencies, evaluate model quality in general or validate the statistical assumptions for correlated questions.

## Reproduce

From a clean checkout, run `python -B -m veritas.paired_threshold` (standard library, Python 3.10+). It recomputes the counts, checks every example in the page against the aggregate input, and prints two matched tables per case. Open `threshold.html` offline to try changes.

To verify the [aggregates](evidence/paired-threshold.json) against the public primary scores, install DuckDB in a separate Python environment and supply the [pinned MMLU-Pro test Parquet](https://huggingface.co/datasets/TIGER-Lab/MMLU-Pro/resolve/b189ec765aa7ed75c8acfea42df31fdae71f97be/data/test-00000-of-00001.parquet).

```sh
python -B -m veritas.paired_threshold --source test-00000-of-00001.parquet
```

The verifier checks the source digest and joins the 1,000 evaluation IDs locally. It writes no labels. The offline path checks accounting, while the Parquet path also checks correctness against the benchmark. Neither performs fresh inference.

## Prior comparisons

Checked on 31 December 2026. [Kübler et al.](https://github.com/amazon-science/LLM-Accuracy-Stats) use paired statistics to detect degradation. [Abbas et al.](https://arxiv.org/abs/2611.32848) study batch effects in quantized models. [FlipEval](https://github.com/amoghsingh130/flipeval) tracks changes in correctness. [PFI-M](https://fragilitymetrics.org/documentation.php) considers sensitivity under fixed margins. Here the changes have to be realized by measured candidate pairings. The [earlier row exchange study](https://github.com/zaki-zzz/Veritas-Context-Lab/blob/1608671a97cedf34f10f3128ad933fde2690bdc2/veritas/row_exchanges.py) examined item-level choices. This example asks about an aggregate paired decision across two exports.

## 中文

[交互试算](https://zaki-zzz.github.io/Veritas-Context-Lab/threshold.html#zh) · [公开归档](PRIMARY.md)

在同一批 1,000 道 MMLU-Pro 十选一题上，FP32 答对 159 题，动态 INT8 答对 134 题。选择生物学案例，只在该科 52 道题中把 BG、DE 换成 BE、DG。两个模型同步调整，每个选项所在的批次行号保持不变。两个模型各自在 14 科的正确数全部保持不变。

两个模型都答对的题从 39 道变为 40 道。仅 FP32 答对的题从 120 道降到 119 道，仅 INT8 答对的题从 95 道降到 94 道。总分差始终是 25 题，分歧数从 215 降到 213。单侧精确 McNemar 检验的 p 值从 0.050726 变为 0.049928。改用双侧检验，两次均高于 0.05。

945 种共用排法，每种选择 14 科之一，再从 20 种局部调整中选一种。264,600 次有方向的调整中，119,472 次保持分科总分，里面有 114 次改变单侧检验判断，来自 20 种起始排法。若再要求所有选项的行号保持不变，39,676 次同分调整中仍有 49 次改变判断。程序用整数作决定，网页显示值才做舍入。

这是从公开分数中事后挑选的敏感性案例。不同排法复用相同题目，不能视为独立样本，也不能将挑选出来的 p 值作为模型退化的独立证明。运行 `python -B -m veritas.paired_threshold` 可从汇总表复算。另装 DuckDB 并提供上方固定版本的题库，可独立重建这些汇总计数。
