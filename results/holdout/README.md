# Do 14 tokens catch every flip? / 只看 14 步能发现所有正误翻转吗？

[Interactive comparison](https://zaki-zzz.github.io/Veritas-Context-Lab/results/holdout/) · [中文交互图](https://zaki-zzz.github.io/Veritas-Context-Lab/results/holdout/?zh) · [Plan committed before inference / 推理前的方案](https://github.com/zaki-zzz/Veritas-Context-Lab/blob/7183ce8cf49be8e7dc56a3b9792f41022040d1c5/results/holdout/PLAN.md)

**The 14-token check caught 18 of 18 changes in answer correctness on 120 fresh pairs. It triggered 68 more alerts on pairs whose scores agreed.**

**比较前 14 步，120 对新输入中的 18 次正误翻转全部被发现。另外 68 对正误未变也触发了警报。**

The cutoff covered all 13 flips in the [original sample](../boundary/README.md). We kept it fixed for 20 new seeds. The model, task and format stayed the same. Each seed supplies three target codes with two placements each. The 60 new codes and 120 prompt arrays were checked against the original set for overlap. The two groups are separate and the six observations per seed are related.

在原组中，14 步覆盖全部 13 次正误变化。我们将这个阈值固定下来，换用 20 个新种子，沿用同一模型、任务和格式。每个种子生成三个目标码，每个码放到两个位置。已核对 60 个新码和 120 条输入均与原组无重叠。两组分别统计，每个种子下的六条观测彼此相关。

| Steps / 步数 | Alerts / 警报 | Caught / 发现 | Missed / 漏掉 | Same score / 同分警报 |
|---:|---:|---:|---:|---:|
| 1 | 22 | 6 | 12 | 16 |
| 8 | 66 | 12 | 6 | 54 |
| 12 | 82 | 17 | 1 | 65 |
| 14 | 86 | 18 | 0 | 68 |
| 32 | 88 | 18 | 0 | 70 |

Both schedules consume the same 246 input tokens. One feeds them together and the other feeds 245 followed by one with the cache. A flip means only one output's stripped first line equals the target. A check fires on different generated IDs, including one sequence continuing past the end of the other. Step 0 in the exported rows denotes identical output IDs. Counts at 1, 8, 12 and 32 steps are descriptive.

两种方式分别一次送完 246 个 token，或先送 245 个再用缓存补一个。只有一个回答的首行去掉两端空白后精确命中，才算翻转。生成 ID 不同或只有一边继续生成就触发警报。数据中 step 为 0 表示序列相同。1、8、12、32 步仅作描述性比较。

| Width / 长度 | N | Both / 都对 | Full only / 仅整段对 | Split only / 仅分段对 | Neither / 都错 | Missed at 14 / 14 步漏掉 |
|---|---:|---:|---:|---:|---:|---:|
| 8 | 40 | 2 | 2 | 4 | 32 | 0 |
| 10 | 40 | 5 | 6 | 1 | 28 | 0 |
| 12 | 40 | 9 | 4 | 1 | 26 | 0 |
| All / 合计 | 120 | 16 | 12 | 6 | 86 | 0 |

[Pairs / 配对](pairs.json) · [Breakdowns by seed, width and position / 按种子、长度与位置汇总](summary.json) · [Configuration / 环境](setup.json)

## Which schedule was more accurate? / 哪种方式答对更多？

In the [original group](../prefill/README.md), splitting gained ten exact answers and lost three (29 to 36). On the fresh seeds it gained six and lost twelve (28 to 22). The direction reversed. Both groups show that changing the schedule can change an answer. They give opposite rankings of the two schedules.

[原组](../prefill/README.md)分段后有 10 道由错变对，3 道由对变错，答对数从 29 升到 36。新组有 6 道由错变对，12 道由对变错，答对数从 28 降到 22。两组都显示输入方式能改变答案，但哪种更准，排序相反。

## Reproduction / 复现

The first two commands require only Python. For 240 new completions follow [the prior environment instructions](../budget/README.md#repeat-inference) and use fresh output directories outside the repository. Put a file named STOP inside RAW to stop between completions. Remove it and rerun to validate and resume.

前两条命令用标准库复算。要跑 240 次生成，沿用前面实验的环境，输出到仓库外的新目录。可在 RAW 目录下放置 STOP 文件，在两次生成之间停下。移除该文件，重跑命令即可核对并续跑。

~~~sh
python -m veritas.holdout_audit
python verify_results.py
python -m veritas.holdout --model MODEL --out RAW
python -m veritas.holdout_audit --model MODEL --raw RAW --out EXPORT
~~~

AI assisted with design, code, execution, analysis and writing. 研究设计、代码、运行、分析和写作使用了 AI 辅助。
