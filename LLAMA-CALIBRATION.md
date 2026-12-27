# Same 945 pairings, different winners across runs · 同样 945 套配对，跨运行首选变了

[Follow-up with CPU metadata](CPU-REPEAT.md) · 两份新任务分别重现了两个旧任务的分数，原任务的 CPU 型号未知。

[Full run](https://github.com/zaki-zzz/Veritas-Context-Lab/actions/runs/52095324014) · [200 score tables](evidence/calibration-llama.jsonl) · [Counts](evidence/llama-summary.json) · [Earlier run](https://github.com/zaki-zzz/Veritas-Context-Lab/actions/runs/52092658152) · [Earlier scores](evidence/llama-check.json)

```sh
python -B -m veritas.llama_replay
```

The two Linux CPU jobs shared the shortest and longest calibration prompts.
Each job produced a unanimous winner on each of these prompts. Neither
winner survived the change of run.

两次 Linux CPU 任务共有最短和最长两道校准题。每次任务内，这两题的
945 套配对各自都选出同一答案。换一次运行，两题的首选都变了。

| Item / 校准题序 | Tokens | Earlier / 旧首选 | New / 新首选 | Worst lead / 最坏领先值（nat） | Changed / 首选变化 |
|---|---:|---|---|---:|---:|
| 167 | 48 | G | B | +0.546759 → +0.050858 | 945/945 |
| 99 | 670 | D | B | +0.648268 → +0.283674 | 945/945 |

Each margin uses that run's own adjacent leader. The graph, weight and
input hashes, ONNX Runtime and NumPy versions agree. All ten reference terms
and 90 conditional terms changed on both shared questions. Within each run
the repeated pair matched and the cache digest held. The processes and
preceding requests differed. The receipts cannot establish identical CPUs
or attribute changes to restarts. **Only two items were repeated.** Each
set of 945 schedules reuses the same 45 pairs.

最坏领先值各自以当次相邻配对首选为基准。两次使用的计算图、权重、输入摘要和
运行时、NumPy 版本一致。每题全部 10 项前缀分数与 90 项条件分数都变了。
每次运行内部，首对重打结果一致，缓存摘要也保持一致。进程和此前处理的请求
不同，托管任务是否用同款物理 CPU 也无法从回执确认。不能把变化归因于重启。
**只有两题重复测量**，945 套调度复用同一批 45 对分数。

## Same 200 calibration IDs · 同一批 200 道校准题

| Export / 配置 | Strict loss / 可落败 | Nine-round miss / 九轮漏检 | A–E first / 指定首行 | Any fixed rows / 任一固定行位 | Leader pair fixed / 保留首选搭档 | Original pair fixed / 保留相邻搭档 |
|---|---:|---:|---:|---:|---:|---:|
| Qwen2.5 0.5B INT8 | 104 | 27 | 79 | 104 | 101 | 37 |
| SmolLM2 360M INT8 | 52 | 10 | 43 | 52 | 50 | 14 |
| Llama 3.2 3B INT8 | 34 | 7 | 25 | 34 | 33 | 14 |

The [row control](ROW-EXCHANGES.md) asks whether a witness exists on each
item. All three tables were free of top ties. On every item with a strict
loss, one exchange of two pairs sufficed with all row positions unchanged.
Configurations differ in more than size. These 200 questions are shared
across exports and excluded from the 1,000-item evaluation.

[行位对照](ROW-EXCHANGES.md)按题独立寻找见证。三份表都没有首位并列。
这批校准题中，每道可落败题都能找到只交换两对、全部行位保持不变的见证。
三套配置除了大小外还存在其他差异。重复使用的 200 题不当成 600 道独立题，
也不并入千题主轮。

**Overlap.** Two questions admit a loss on all three configurations.
The seven Llama misses are disjoint from both earlier miss sets. At least
one configuration misses a loss on 43 distinct items. Llama's loss and miss
rates are 17.0% and 3.5% of 200. Nominal exact 95% binomial intervals under
independent sampling are 12.07–22.94% and 1.42–7.08%. The filtered
deterministic split limits generalization.

**交集。** 三套配置共同可落败的只有 2 题。Llama 的 7 道漏检与前两套的漏检均无
交集。至少一套配置漏掉的共 43 道不同题。Llama 的落败和漏检分别占 200 题的
17.0% 和 3.5%，独立抽样假设下的精确二项 95% 区间分别为 12.07% 至 22.94%、
1.42% 至 7.08%。确定性筛选限制了向其他题库的外推。

## Answer key and provenance · 答案核验和来源

The new 3B run made 9,400 calls. Of the 34 questions that can change
winner, 24 change only between incorrect answers. Four can go from right
to wrong and six from wrong to right. The adjacent matching scores 28/200.
This scoring path uses the letter plus a newline with no demonstrations.
It does not measure standard MMLU-Pro accuracy.

3B 全量校准共 9,400 次调用。34 道可变题中，24 道只能从一个错项变成另一个
错项，4 道能由对变错，6 道能由错变对。相邻配对答对 28 题。这里用无示例的
标签加换行计分，不能解释为标准 MMLU-Pro 成绩。

The default replay checks all score-derived fields and conservation of
correctness totals. For an independent answer join, use the
[pinned test file](HELDOUT.md) with DuckDB 2.0.1 and fsspec 2026.9.0.

默认复算核验分数推导结果和对错汇总守恒。额外提供[原始题库](HELDOUT.md)
并安装上述依赖可按题号重算对错，无需下载模型。

```sh
python -B -m veritas.llama_replay --source test-00000-of-00001.parquet
```

[Runtime details](LLAMA-INTEGRATION.md) · [Evaluation noise](https://arxiv.org/abs/2612.01085).
Reviewed 2026-12-27. Prior work studies GPU server state and request order.
This comparison uses CPU score tables under a fixed scoring protocol. The
source of the observed drift remains open.

[运行详情](LLAMA-INTEGRATION.md) · [评估噪声相关工作](https://arxiv.org/abs/2612.01085)。
2026 年 12 月 27 日对照。已有工作研究 GPU 服务状态和请求顺序，此处比较
指定配对协议的 CPU 得分表，尚未确定漂移来源。
