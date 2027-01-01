# Decision stability · 批次决策稳定性

## Can a positive margin travel? · 换环境后，原有正边距还成立吗？

Frozen extension dated 2027-01-01, before collection of these Linux jobs.
The [Windows primary results](PRIMARY.md), [calibration row reversals](ORDERED.md)
and [earlier CPU study](CPU-REPEAT.md) are already known. No new
questions, training, external registration or edits to the original lock.
This is an independent execution of the published collector, not a new
independent sample of questions or an outside replication.

Run the two public Qwen exports from [evaluation v1](EVALUATION.md), each
in three fresh Ubuntu 24.04 hosted jobs. Use the unchanged heldout
collector and verify all 1,000 input commitments, 45 ordered-by-index
pairs, repeat, solos and cache checks per job. The run codes primary,
restart-1 and restart-2 label three independent runner allocations per
export. CPU type can coincide. Do not assume the two exports share a
machine. Record platform, CPU description, package versions, process
identity, invocation and archive digest. No order or thread changes.
No sharding, appending, filtering, replacement or pooling. Retain the
failure stage and progress count of an incomplete job. Any new attempt
needs a separate record. Keep the two Windows tables as the fixed source.

For each item let a be the earliest winner in the five adjacent pairs
on Windows. For a table T let g(T,a) be the smallest lead of a against
any rival on any of the 945 matchings. Add stored binary64 components
exactly. The primary denominator is all items with g(Windows,a) > 0.
Count those with g(Linux,a) <= 0 separately for each job. Partition into
strict loss and tie-only. Separately partition by whether the Linux
adjacent winner differs. Report zero counts and both denominators.
Also compute the same comparisons for all three forward Linux-to-Linux
job pairs per export, using the first job of each pair as source. A
single violation disproves unchanged portability for that fixed set.
Zero violations are finite observations only.

Secondary checks, for each job separately:

1. Recompute the original within-job adjacent winner, strict losses,
   nine-round misses, solo winner, and scheduled winners. Compare with
   Windows item by item, including both directions of a missed-loss
   change and the number of items with any changed scheduled winner.
   Distinguish identical score tables, identical winner vectors and
   identical totals. Use the original tie rule. No answer keys.
2. For a Windows-positive item calculate the drift d = Linux minus Windows
   on each endpoint score. Compare two post hoc sufficient bounds on
   the new lead. Add to the Windows minimum either the least drift of a
   minus the greatest rival drift (independent) or the least feasible
   drift difference on a shared matching (joint). Require independent
   <= joint <= measured Linux minimum. Count positive lower bounds and
   conservative rejections against direct evaluation. Keep both even if
   tied. These checks require both complete tables. They save no calls.
3. Verify all decisions and minima against independent enumeration,
   including constructed ties, changed leaders and unavailable edge
   combinations. Do not use raw byte differences as evidence of a
   changed decision. No accuracy, speed, CPU causation or novelty claim.

[Abbas et al.](https://arxiv.org/abs/2611.32848) study measurement
artifacts in quantized evaluation. [Serving-context classifiers](https://arxiv.org/abs/2610.09111)
address margin stability. [Detent](https://arxiv.org/abs/2611.10611)
targets batch-invariant serving. This test asks whether a fixed, already
certified label remains strictly ahead over the same finite set when
all scores are measured again. Environment, OS and hardware can vary together.

以公开 Windows 得分表中相邻配对的首选为固定对象。只在原先对 945 种配对都
严格领先的题目中，统计换环境后出现严格落败或最低领先值恰为零的数量。两种精度
各用三台次云端 Linux 运行器，逐次报告同一批千题，不能算作六千道新题。
另查首选变化、九轮漏检的双向变化，以及独立极值与可行组合给出的保守界。
复测会重新采集完整分数，不能据此主张节省推理、改变正确率或归因于某款 CPU。

## Fixed-table comparison · 固定分数表对照

For even K ≥ 2, one target and exactly one measured score pair per edge i < j, return the minimum target lead over perfect matchings and one attaining matching. A lead of zero is a tie. A strict certificate requires a positive minimum. Add the reference and conditional components as exact values of the stored numbers. Input order must not change the witness.

偶数 K、一个目标、每个 i < j 恰好一次测量。输出所有完美配对下目标的最小领先值及一个达到它的调度。零差距算并列。分数两部分按存储数值精确相加。打乱输入行不改变见证。

The archived 5 × 5 fixed-slot experiment has 120 schedules. The extension uses all 45 recorded edges and 945 schedules per item with the smaller index in slot zero. The two rates are distinct. No guarantee extends to an unmeasured orientation, another runtime or B > 2. The comparator enumerates every complete schedule independently. Measure how many strict losses a fixed nine-round rotation misses using the same 45 edges. Compare every returned minimum and witness to exhaustive search.

原固定槽位实验有 120 种调度。扩展使用 45 对实测分数，每题 945 种调度，编号小者占第一槽。两套口径分开报告。只保证已测方向和固定分数表。对照独立穷举，主指标为同样 45 对输入下固定九轮方案漏掉的严格落败案例数，逐题核验最坏分差和见证。

## Release check · 发布检查

[Review rules / 评审规则](AGENTS.md) · [Evidence / 证据](evidence/claim.json)

Run `python reproduce.py` from the repository root with Python 3.10+ and the standard library. This replays a bounded comparison offline. Source review and a fresh run of `python reproduce.py --promote` are required for every public claim.

Python 3.10+ 标准库即可在仓库根目录离线复算。每次公开宣传前须复核原始来源并在对应提交重新执行推广检查。

## Row-preserving partner exchanges · 固定行位交换搭档

2026-12-27. [LLM-42, Figure 7](https://arxiv.org/html/2601.17768v2)
discusses position invariance. [Abbas et al.](https://arxiv.org/html/2611.32848v1)
compare batch compositions. Our existing pairing code enumerates fixed slots or
all pairings. This post hoc control compares two schedules at a time, holding
the row of every label fixed. Use only the two frozen 1,000-item primary
tables. Exclude labels from the answer key, calibration, restarts, prompts,
model calls and changes to the five frozen tests.

Group the 945 schedules by the five smaller endpoints in their pairs. The
adjacent winner (smallest index on a tie) must lead strictly in one schedule
and trail strictly in the other. Count items with any such pair, with just
two pairs exchanged, and with a reversal in the A–E first group. Report
intersections with fixed-rotation misses. Compare that single group with all
42 groups on the same items. Count per-exchange hits separately. For a single
exchange also check whether the leader's partner, or the unique winner's
partner in the losing schedule, can stay unchanged. Count overlapping sets
and the subset keeping the leader's original adjacent pair. Record top ties
and exceptions. Compare integer sums of stored binary64 terms. The item CLI
must show complete schedules and exact margins, or report no qualifying
witness. Validate against exhaustive enumeration and run python reproduce.py.
This controls row positions within each witness, not runtime state or accuracy.

只读两份主轮分数。按各对中编号较小的五个选项分组。同一组内每个选项的行位
保持不变。相邻配对首选须在一套调度中严格领先，在另一套中严格落后。分开统计
任意组内反转、仅交换两对、固定 A–E 在首行、九轮漏检交集。另查首选的搭档
不动、首选原相邻搭档不动、反超者搭档不动三种可重叠条件。每题可选不同见证，
另报同一交换在全部题上的范围。已存分数精确相加，逐题展示配对与分差，保留
并列与反例。这是事后诊断，不改变冻结实验和检验，不推断底层算子或答题正确性。

## Primary fallback witnesses · 主轮回退分歧

Review dated 2026-12-27. [Kasa et al., Appendix B.22](https://arxiv.org/html/2610.09111v1)
already study canonical recomputation for low margins. Our [calibration viewer](stability/README.md)
already enumerates schedules. This separate post hoc diagnostic explains every
disagreement between independent extrema and the exact margin rule in the
published primary INT8 archive. Count the same questions on both sides. Each
unnecessary route under the bound must have a pair of incompatible extreme
edges, a strictly positive feasible minimum, and a matching attaining it. Record
whether the adjacent and one-row choices agree. Break ties between identical
extrema by the tuple order of score, candidate and partner, choosing the
smallest tuple for the minimum and largest for the maximum. This describes
one witness per question. The three overlap counts depend on this choice.

Bind the local bilingual page to the archive SHA-256. Project the two terms
of each endpoint exactly onto the common binary integer lattice. Compare
all 945 schedules per discrepancy in the browser with offline enumeration.
Keep prompts, keys and nonprimary runs out. No changes to the evaluation lock,
prior calibration interface, models or test family. No latency interpretation.

仅解释已公开 INT8 主轮的回退分歧。独立界把同一候选排给两个搭档时，列出冲突的
两条边和实际达到最差值的完整配对。按分数、候选、搭档的元组顺序选一组极值，
重合类型计数以此约定为准。离线页逐题重算 945 套配对，按题汇总，保留原档案摘要。
不读取答案、题干和复测，不新增确认性检验，也不据此估计推理加速。

## Experimental envelope · 实验性包络

`python -m veritas.scale_envelope` shows a counterexample and [the protocol](MATCHING.md) specifies the supported one-layer calculation. A strict gap certifies the given bounds. Overlap means unresolved. Treat data from a new runtime as a separate measurement.

该命令复算一个反例。[方案](MATCHING.md) 限定在单层理想计算。只有严格分离才通过，区间重叠保留为未决。更换运行时另测。

## Held-out study · 留出研究

[Protocol / 方案](HELDOUT.md) · [ID manifest / 编号清单](evidence/mmlu-pro.tsv)

Lock 200 calibration and 1,000 evaluation IDs before inference. Accept exactly ten nonempty distinct choices, nonempty prompts and coherent keys. Remove repeated normalized prompts before ranking with the public seed. Export only split, source ID, category and SHA-256 fingerprints. Verify file hash, split counts, row uniqueness and disjointness during replay. Raw text and labels stay outside this repository.

推理前锁定 200 道校准题和 1,000 道留出题。只保留十项非空且互异、题干非空、答案字段一致的题，按规范化题干去重后用公开种子排序。仅导出分组、编号、类别和摘要。复算检查文件摘要、分组计数及组内组间唯一性。仓库不包含题目正文与答案。

The cohort is an input commitment. A successful replay of its manifest cannot serve as a result on real questions. Keep the empirical comparison on archived synthetic scores separate.

题单只固定输入。清单通过不代表真实题推理完成，与已归档的合成题测量分开报告。

## Calibration · 校准

Before opening evaluation outcomes, validate the pinned source and manifest, then verify exact token boundaries for all 200 calibration prompts. Lock the order, tokenizer and token digests. Use the 45 measured conditional pairs plus the repeated first edge, record cache equality and elapsed time, and compute the margin cutoff only on the calibration split. Each result belongs to one process and one export. Keep incomplete attempts separate. No raw text, labels or file paths enter public results.

读取留出集成绩前先验证原始文件和题单，检查全部 200 道校准题的分词边界，固定顺序、分词器及词元摘要。逐题记录 45 对条件分、重复首对、缓存一致性和耗时。阈值只用校准集计算。每组结果限定为同一进程和同一导出，未完成的批次另存。公开结果不包含原文、答案或本机路径。

The calibration replay also evaluates all 640 anchored rotations as a sensitivity analysis. The fixed 0–9 wheel is primary. For each rotation count items with a strict loss missed by all nine schedules. Treat each question as one unit. Report two-sided exact 95% binomial intervals on the fixed-wheel miss count and the count of strict losses. The fitted route fraction describes this calibration set only.

附加复算覆盖全部 640 套含相邻配对的轮转方案。主比较固定为 0 到 9 的初始次序。按题统计九轮都未发现的严格落败，并对固定轮转漏检数及严格落败数给出双侧 95% 精确二项区间。拟合所得回退比例仅描述校准样本。

## Frozen evaluation v1 · 留出评估第一版

Add the paired FP32 calibration as a separate control with identical tokens and independent process. Bind two cutoffs to the calibration receipts. Never transfer a threshold between exports. If no losses occur, that export has no estimated margin policy. The frozen evaluation order has SHA-256 b777ffaea1190704d9b14844269edb8357e0464e231809931f5b54de46340499 over the 1,000 token descriptors. Keep raw prompts, label answers and file paths out of records. A separate selection file binds the study design before first evaluation.

将同词元的独立 FP32 进程列为校准对照。阈值绑定各自校准回执，禁止跨导出迁移。若无落败则不估计该导出的低边距策略。留出题顺序与词元摘要先锁定，不记录题面、答案或本机路径。首次留出运行前须冻结独立方案文件。

Each fresh process collects the original 47 calls and ten one-row cached continuations per evaluation item. Alternate whether the ten calls run first or last by item parity. Require unmodified one-row and duplicated caches, matching first-edge repeat, finite scores and validated token commitments. Preserve nanosecond stage timings, checksums and ordering. A prefill or decode failure keeps the incomplete process separate. Log verified progress between atomic records. Only complete processes may enter aggregate analyses. Rerunning starts a new process and output directory.

每个独立进程在每题 47 次调用外，再实测十次单行缓存续写。按题序奇偶交替先后。核对单行与双行缓存、首对重复、分数有效性及词元承诺。逐阶段保留纳秒计时和摘要。出错保留未完成进程，禁止拼接。仅完整进程可以汇总。重跑须用新进程和新目录。

## Exact fixed batches · 完整固定分组表

Given K labeled candidates and a complete table of integer total scores for every size-B subset in increasing row order, compute a designated candidate's worst lead over all equal-size partitions. Use 2 ≤ B ≤ 4 and K divisible by B. Assume context-independent reuse of each measured group. Return an attaining partition, whether the worst lead is positive, zero or negative, and the number of representative external groups. Reject malformed and incomplete tables. Preserve the frozen pair protocol unchanged.

输入为 K 个编号和每个 B 元子集按编号升序一次测得的整数总分。B 取 2 至 4 且整除 K。假设每个分组的分数可跨调度复用。对指定候选求所有等大分组划分中的最坏领先值，给出达到该值的完整划分、正负及并列状态和外部代表组数量。拒绝缺漏与格式错误，不修改已冻结的两两配对方案。

Use a weighted representative family after removing the target. Compare its disjoint maximum with the full external table on the same companion sets and every returned margin and witness with independent enumeration on small synthetic tables. Count retained rows separately from measured groups. This prototype does not bound unmeasured activations or reduce model calls.

删除目标后采用加权代表集。对相同搭档集合比较压缩前后的可行最大对手分，另用小规模合成分数全枚举核对最差值与见证。分别报告保留行数与原始测量组数。不对未测激活给界，不减少模型调用。

## Attainable layer maxima · 多层可达极值

For synthetic nonnegative integer rows and one to four signed integer matrices, alternate shared unsigned 8-bit nearest-even quantization and row-local linear maps with ReLU. Use ideal rational arithmetic, no bias, and fixed-size subsets of distinct row IDs. Track which rows can jointly attain all prior maxima. Return one attaining batch and an exact final sum per target and reachable maximum sequence. Equal rows with different IDs remain selectable.

Compare against independent rational forward passes on all subsets. Check every target, trace, score and batch witness, including ties, insufficient slots and all-zero inputs. Count target-batch pairs and distinct target-trace pairs separately. Do not interpret the difference as runtime improvement. This synthetic test leaves the held-out protocol and frozen model inputs unchanged.

对合成非负整数行，交替计算共享无符号 8 位最近偶数舍入与逐行整数矩阵投影、ReLU，限一至四层，无偏置。对每个目标及可达的逐层最大值序列，返回一组同时满足各层约束的批次与最终坐标和。以精确有理数穷举所有子集，对照每条序列、分数及见证。分别计数目标与批次组合、目标与极值序列组合。计数差不能解释为实测提速。该实验独立于留出评测。

## Calibration frequency · 校准集落败频率

For the same two calibration archives only, count strict losses and top ties
of the adjacent winner under every fixed-orientation perfect matching.
Compare exact subset counts against independent integer enumeration on
each item. Report questions missed by the fixed wheel separately from the
number of losing item–matching combinations on those questions. Each
matching has equal weight in this descriptive scenario. Compute expected
misses under nine independent uniform draws with replacement separately.
Those draws need not cover all edges. Keep the evaluation lock, collector,
primary endpoints and statistical unit unchanged.

仅对两个已公开的校准档案，逐题计算相邻配对首选在全部合法配对下的严格落败与并列次数。
用独立整数穷举核对子集计数。分别报告固定轮转漏掉的题数与这些题对应的落败组合数。
均匀权重是情景假设。另算九次独立有放回抽样的期望漏检题数，该抽样不保证覆盖全部边。
此项为探索性复算，保留原留出方案、采集器、主指标与统计单位。

## Browser replay · 浏览器复算

Use the same two public calibration archives, ten fixed-oriented labels per item.
The browser receives 90 exact endpoint scores per item in lexicographic edge
order on a shared integer lattice. Verify the projection against the archives.
Evaluate all 945 matchings of each item, tracking strict losses, ties, the
fixed wheel and the worst witness for the adjacent leader. A point in the
viewer must identify the matching and its exact signed lead. Export a
self-contained selection with the source digest and a SHA-256 payload digest.
Do not read evaluation outputs, run inference or require a remote backend.

Separately, expose the twelve synthetic rows and their three projections.
For each listed batch size and target, group exhaustive subsets by the exact
maximum sequence. Show attained scores and a realizing subset. Compare both
browser engines against the independent Python reference, including every
schedule gap and every synthetic target-subset record. Test keyboard, narrow
screens, Chinese and English. The controls use different data and assumptions.

网页只用已公开的校准档案。将十个候选的 45 对得分按固定方向、字典序转为同分母整数，
逐题比较全部 945 种配对、固定九轮及最差见证。每个点可回查配对与精确领先值。
导出附原始档案摘要与载荷 SHA-256，离线可验，无需远端服务，不读取留出成绩。
合成页对 12 行、3 层样例逐个重算，按极值序列归并，保留真实可达的批次和目标得分。
浏览器程序按完整逐项结果与 Python 对照，检查中英文、小屏和键盘操作。

## Reachable winners and correctness · 可达首选与对错变化

Exploratory calibration analysis only. Keep the input and evaluation locks,
scoring rule, primary end points and thresholds unchanged. Use the two
pinned 200-item calibration archives. Compare every schedule with the
adjacent winner. The fixed nine rounds exclude the reference. Even when
they agree with one another, they can all differ from that reference.

Resolve ties by lowest option index after exact summation. For each
option, count matchings selecting it by fixing its incident edge and
counting completions in which every remaining endpoint loses to its
score and tie priority. Independently enumerate all 945 matchings with
integer arithmetic. Compare all ten counts on each item. A hypothetical
key can change correctness exactly when it belongs to a non-singleton
set of reachable winners. Apply the same test to the union of adjacent
and fixed-wheel winners. Report missed item–key combinations separately
from questions. These counts require no benchmark labels.

Optionally join only the 200 calibration IDs to the pinned MMLU-Pro
file after checking its digest. Compare aggregate counts to the archived
summary, including transitions, shared-schedule accuracy range and
misses relative to adjacent. Publish no labels, prompts, private paths
or per-item correctness. Offline replay checks the reachable sets and
internal arithmetic of the summary. A separate source-backed replay is
required to verify actual correctness. Neither reads evaluation outcomes.

仅做探索性校准复算，不改变留出方案。按存储数值精确相加，同分取小编号。
逐题比较按边计数与独立整数穷举得到的十项胜出次数。若可达首选至少有两个，
其中每个编号作为假设答案时都可能改变对错。九轮对照必须加入初始相邻配对。
按题目与假设答案组合统计漏检，与真实答案对照分开。

真实对错由校验摘要后的题库按 200 个校准编号关联。只发布汇总，禁止包含
逐题答案、对错、题面或本机路径。无题库时仅核对可达性与汇总算术。
完整核验需原始文件。两种路径都不读留出结果。

## Second-family calibration · 第二模型家族校准

Test the collector against the pinned SmolLM2-360M-Instruct quantized
ONNX export in veritas.family. Use exactly the 200 existing MMLU-Pro
calibration questions in order with the same prompts and measured branches
as the Qwen calibration. Preserve natural tokenization independently per
model. The SHA-256 of the ordered Smol token descriptors is
5aeb52f54db6e75c558e29ed5b72a10dc82eeb0e6bc04f4e26b343484236811b.
A separate, input-only check of the 1,000 evaluation descriptors gives
db2f3d3b5a0244fc40a5986b17d6834220f89105450c10a4ba00a24195b0ba0b.
This extension never consumes evaluation outputs. Do not update the
primary protocol, cutoffs, study lock or collector.

Run a single end-to-end integration test on Linux. One prompt prefill,
45 pairs in alternating order by question and a repeat of the first pair
per question. Reuse the production session, scoring and cache checks.
Reject token drift, repeated-pair drift, cache mutation, missing or extra
records and mixed processes. Do not combine partial attempts. Emit only
a verified calibration archive and aggregate summary, without source
text, individual labels or local paths. A non-repeating choice is a
possible result, not a condition for a passing test.

Compare fixed nine rounds to all 945 schedules per question, exact
adjacent margin to exhaustive enumeration, and reachable winners to
the source-backed changes in correctness. Distinguish strict defeat,
winner changes and correctness changes. Recheck counts offline against
a separate integer enumeration. Report question-level intervals and
separate host, tokenizer and export differences. No speed comparison,
causal attribution or evidence about unmeasured orientations or models.

复用同一份 200 题清单，新增 SmolLM2 量化导出的端到端校准测试。每题预填一次，
测量全部 45 对并重复首对。独立核对分词、进程、缓存、首对复测与回执完整性。
真实答案只参加得分归档完成后的汇总核验。分别报告严格落败、首选变化和对错变化。
允许无翻转结果。保留平台与模型差异，禁止把结果归因于单一因素。
千题仅校验输入，不读取推理结果，不修改原留出方案。

### Paired calibration replay · 配对校准复算

Join the two INT8 archives only on the identical ordered 200 calibration IDs.
Report paired counts (both, Qwen only, Smol only, neither) for a strict loss
of the adjacent leader and for a strict loss missed by all nine wheel rounds.
A tie is not a strict loss. Compare the exact guard with all 945 matchings
per item. Report configuration overlap descriptively. Differences can include
host and tokenizer effects. Do not tune the locked Qwen cutoff or access
held-out scores. Offline replay verifies the aggregate identities. The
optional pinned source additionally verifies all correctness counts.

两份 INT8 记录须按同一顺序逐题配对。分别统计相邻配对首选严格落败、
固定九轮漏检在两个配置的交集、两侧独有数及均未发生数。平局单列。
跨环境差异仅作描述，保持原阈值和留出实验不变。离线复算检查统计恒等式，
指定原始题库后再核对全部正确性计数。

## 3B integration boundary · 3B 兼容性边界

Exercise the existing pair scorer on the pinned onnx-community
Llama-3.2-3B-Instruct-ONNX INT8 CPU graph. Validate file hashes, graph I/O
and both input commitments before inference. For this integration test use
exactly the shortest and longest *calibration* prompt by token count,
first index on ties. Require a complete 47-call record for each, immutable
cache digests and byte-identical repeated scores. Cross-check the target
margin and witness against all 945 matchings. Uploaded files may only
contain metadata, aggregate checks, input digests and scores. Do not
redistribute the model. This test measures compatibility at two lengths.
No incidence, quality, host speed or held-out claim follows.

固定 3B 计算图、权重、分词和两组输入承诺。只选择校准集中最短、最长提示各一题，
等长取最前题号。每题验证完整的 47 次调用、缓存不变、首对复测及 945 套配对下的
最差分差和反例。只上传元数据、摘要、核验结果和分数，不分发模型。两点兼容性测试
不用于估计发生率或准确率。保持原有执行配置和千题留出流程不变。

Bind the first successful Linux receipt to the input commitments. Replay
the raw pair scores and the two integer-oracle checks on every release.
首份 Linux 成功回执绑定原始输入承诺。每次复算同时检查原始分数及两次穷举结果。

## Primary evaluation replay · 千题主轮复算

The verified primary pair from protocol 4aa63b5 is a separate result.
Keep the exact score archives, host timings and ordered digests, with no
source text, local paths or keys. Check two SHA-256 commitments against the
independent post-validation receipt. Offline replay reproduces unkeyed
counts, both intervals, all 640 anchored rotations, the five fixed paired
tests and aggregate conservation. Source-backed replay must also match
all correctness transitions. Preserve protocol, cutoff and selection.
Never pool process restarts. Compare the 1,000-item fixed wheel against
the exact guard counting undetected strict losses on the same scores.

主轮与校准、重开进程复测分别归档。主轮的两份原始档案均已完整验收，
只保留得分、耗时与摘要。离线核对两份归档摘要、两类区间、轮转分布、
既定检验和汇总关系。提供原始题库时逐项复算正确性转移。保持冻结方案不变。

## Is the one-row choice reachable? · 单条首选能否由配对得到

Post hoc diagnostic on the two already published primary score archives.
Do not change the primary tests, the collector, the cutoff or the five
predeclared contrasts. Fix the target to the measured one-row winner
(smallest original index wins ties). For each candidate partner, minimize
the strongest competitor over completions by bottleneck matching. Return
the best signed lead, the winning rival among the others and an attaining
complete matching. On equal best margins prefer the highest rival index
after resolving each matching's opponent ties by smallest index. Equivalently
maximize (target margin, index of the best opponent) lexicographically.

Compare the result, tie decision and witness against all 945 matchings of
each of the 2,000 question/export tables. Count cases where the one-row
choice wins all, some, or no matchings. Compare reachability using the
adjacent schedule alone, adjacent plus the nine fixed rounds, and all
matchings. Retain all unanimous disagreements as examples. Do not use
benchmark answers or mix process restarts. Measure missed reachable
targets and separate irreducible disagreements within the measured pair
space. This diagnostic assumes access to single-row calls and cannot be
used to claim reduced inference cost.

主轮归档后的探索性诊断。以单条实测首选为目标，计算它在合法配对中的最好
分差及见证。固定目标搭档后，对其余候选求瓶颈匹配。每套配对中并列取原始
编号最小者。最优分差相同时，选最高对手编号，保留一套实现该结果的完整配对。
逐题穷举核对是否达到最优值、是否能胜出。按全胜、部分胜出、从未胜出分类。
分开报告漏掉可达首选与任何配对均无法恢复单条首选的情形。只读已发布分数，
不用标准答案，不合并复测，不增加确认性检验，不据此推断服务时延。

## Both orders within each pair · 双向行位

2026-12-27. [Abbas et al.](https://arxiv.org/abs/2611.32848) cover batch
composition and padding. [Kasa et al.](https://arxiv.org/abs/2610.09111)
analyze serving context. [Representative sets](https://arxiv.org/abs/1304.4626)
provide the combinatorial background. The earlier Q5 control reversed a few
schedules. The fixed-row exchange study used one orientation per pair.
Here the question is whether measuring the other orientation changes the
worst feasible lead or reveals additional strict losses on the same prefix.
This follow-up was planned after the fixed-order and CPU results.

Use all 200 calibration items in the original order per export. Independent
Linux jobs for Qwen INT8, Qwen FP32 and SmolLM2 INT8. Keep the frozen token
digests, model files, 5/1 threads and runtime. Record CPU model and selected
flags. One model session per job. No answer key or host identifiers. For
each item prefill once, duplicate its cache, measure both directions of each
of 45 pairs and repeat the first edge of each block. Odd items use forward
then reverse, even items reverse then forward. Each block uses the previous
lexicographic order on odd items and its reversal on even items. Normalize
reverse outputs to original candidate IDs before recording. 93 calls per
item, 18,600 calls per complete job. Check prefix, cache, repeated pair,
input and process IDs. Reject incomplete or mixed archives. Preserve failures.

Keep the reference winner from adjacent pairs with the lower index first
(ties to the lower index). Compare the minimum lead across all 945 original
matchings with the minimum across all 30,240 oriented matchings. Report
strictly negative minima, zeros, new losses and changed minima separately
per export. Compare all 9,000 edge pairs per export after aligning labels,
separating changed output digests from changed conditional scores. No
pooling or inference about other hardware. Two outputs of one edge must
come from the same orientation. A witness must contain the selected oriented
edge and cover each candidate exactly once. Check the quadratic solver
against exact enumeration. Include a deliberately asymmetric unit example
even if the runtime is symmetric.

三种导出分别覆盖原来的 200 道校准题。同一次前缀计算下，45 对各测正反两个
行序，各重放首对。按候选编号对齐输出，分开报告完整输出摘要和条件分数的
变化。对原相邻配对首选，比较 945 套与 30,240 套配对下的最坏领先值。
同一对内的两个分数必须来自同一个方向。严格落败、并列边界、新增落败和
最坏差值变化分别统计。用独立枚举复核每个结果。各任务独立报告。

## Crossed CPU repeat · 交叉复测

2026-12-27. [Ronan](https://arxiv.org/abs/2612.01085) studies GPU evaluation
noise. [ONNX Runtime](https://onnxruntime.ai/docs/performance/quantization.html)
documents possible U8S8 saturation. [Issue 34809](https://github.com/microsoft/onnxruntime/issues/34809)
compares integer products and kernel performance. Here we compare the actual
two shared Llama inputs across processes, short request histories and a
session option, with a separate known-answer product in each process.

Keep the frozen 3B export, 5/1 CPU threads and the two calibration length
extremes. S is item 167 and L is 99. Each of two hosted Linux jobs runs
eight fresh sequential processes. The schedule (precision, order) is
default SLSL, 1 SLSL, 1 LS, default LS, default LS, 1 LS, 1 SL, default SL.
Use an unmodified session for default or set session.x64quantprecision=1.
One process reuses one model session. Each letter costs 47 calls, or 940
model calls per job. Identify logical CPU model and selected feature flags
only. Never archive host identifiers, tokens, prompts, answers or weights.

Compare the same item across paired settings, same-process repeats, fresh
processes with matching first two calls, reversed order and matched jobs.
Report score differences, top ties and changed winners among 945 schedules.
Test a small U8S8 product against exact integers at safe and high input
amplitudes. A score change, a null result or a failed arithmetic control
must remain visible. No dropping or pooling jobs. No conversion of these
two length-selected prompts to population estimates. A reversal across
processes can reflect unmeasured state. CPU features alone do not identify
the operator responsible. Preserve the old records and primary experiment.

两份 Linux 任务各跑八个新进程，在相同两个长短样例上交叉测试默认模式和
精度选项。同进程复测、同序新进程、换序、设置切换和跨任务分别比较。
另用有精确整数答案的小矩阵记录计算差异。只保留处理器型号和指定指令特征，
不保存设备标识、原题、答案或权重。两题只做定点诊断，不外推发生率。

### Replay both CPU receipts · 双路回执复核

Archive both complete jobs from the same frozen commit. Bind each raw
receipt to its lane and SHA-256. Report the number of differing score
tables, prefix and cache digests, adjacent winners and schedule winners
for every predeclared contrast. Count complete score-table matches to each
historical job separately for each item and setting. Mark unmatched tables
explicitly. Keep the control error counts and top ties. The 945 schedules
share scores and cannot be treated as independent replicates.

As a post-run diagnostic, compare every high-amplitude control vector
against both exact sums and simulated adjacent-product signed 16-bit
saturation. Do not infer the model's execution path from a separate graph.

两路完整入档，逐项比对原记录。按题和精度设置归类，未匹配也计入分母。
分别记录前缀、缓存、分数、首选与整数对照的变化。调度共用分数，不能视作独立试验。
事后将全部高幅度对照输出与精确和及相邻两项的有符号 16 位饱和模拟逐一比对。

## Archived 3B results and two-run contrast · 3B 校准归档与双次对照

Review 2026-12-27. [Existing run-to-run noise analysis](https://arxiv.org/abs/2612.01085)
studies GPU serving. Here we compare the two calibration inputs shared by
two Linux CPU runs. Match input digests, source IDs, labels and ordered edges.
Report each run's adjacent decision, signed worst lead, number of top ties
and how many of the same 945 schedules change winner across runs. Record
changes of raw components separately. These two length extremes cannot
estimate a restart rate or isolate the host, request history or any operator.

Replay all 200 new measurements, preserving both earlier rows separately.
Compare every summary field with a source join if provided. Without it,
check conservation of correctness counts and recompute all other fields.
Apply the row control to Qwen, Smol and Llama on the same 200 calibration
IDs. Compare the A–E first group with all groups per configuration. Check
item lists and fixed-wheel intersections. No changes to held-out evidence.
This replay must not launch any model or depend on downloaded code.

仅核对两次独立任务共有的两道长短样例，逐调度比较赢家、最坏分差、并列与
端点分数变化，保留旧数据。不能据此推断重启影响比例或原因。200 题完整归档
与原样例分开。按相同题号对照三套配置的行位控制和固定九轮漏检。答案统计
不带原题库时仅查守恒，提供原题库才核验对错。留出题和原有五项检验保持冻结。

## Three-family calibration check · 三套配置校准检查

Extend the 3B scorer integration to every frozen calibration ID. Use the
pinned graph, external data, tokenizer, CPU runtime, five intra-op threads
and the same 47 calls per item as the smaller exports. One new process
collects the 200 items in order, including fresh measurements of both
previously tested extremes. No appending, sampling by score or recycling
smoke-test rows. Verify the exact input commitment, cache, repeated call,
timing and complete 45-edge coverage before aggregation. Compare both
length extremes with the earlier integration scores. Report any drift
without silently rejecting a valid new run. Do not pool hosts or repetitions.

For every question compare the guard's exact signed margin and witness
to exhaustive matching, and every option's schedule count to independent
integer enumeration. Tabulate all eight membership combinations in
Qwen, Smol, Llama order separately for strict losses and for wheel misses.
The Qwen × Smol projections must reproduce the two-family tables. Check
each model's marginals, including the all-negative case. Compare the
3B choice and correctness counts under the same scoring protocol as
Smol. Only verification joins the pinned source answers. Never include
questions, labels, individual correctness or local paths in an archive.
This is a software integration and exploratory calibration analysis, not
the 1,000-item evaluation. No threshold or evaluation lock changes.

在第三套配置上从头采集 200 题。每题 47 次调用，单进程完整测量。
原先两道长短样例只作对照，若跨进程有差异须保留并报告。逐题穷举核对
最差分差、反例与各选项胜出次数。按 Qwen、Smol、Llama 顺序统计三者的
八种交集，严格落败与九轮漏检分开统计。前两套配置的投影须与已验证的双模型
结果一致。单独检查各配置边际计数，允许零次变化。真实答案只在复算时参与，
仅保留校准结果和汇总。千题留出方案及其阈值保持不变。

### Ordered-pair replay · 双向行序复算

Bind the three LF archives to their own hashes and export names. Each one
must contain the original 200 calibration IDs and 90 measured directions
per item, plus the two repeats. Recompute both signed minima per item,
validate the witnesses and report exact per-export counts separately from
the synthetic controls. A different partner is a different intervention
from changing row order within an otherwise identical pair.

三份回执逐一绑定摘要、模型和 200 个原始校准编号。逐题核对 90 个实测方向和
两个重复调用，重算两组最坏分差并核验见证。分别报告每份导出的实测数据，
区分更换搭档与同一对换行，保留非对称的合成对照。

**Exploratory comparison added after collection.** Hold row order fixed.
For each export, compare its earlier calibration archive with just the
forward block of the new job. Require equal model metadata and input
commitments, different process IDs, all 200 items and all 945 matchings.
Report prefix and cache changes before pairing, changes to the adjacent
winner, and items with any changed winner. The score tables here have no
top ties. Stop on a top tie instead of silently applying an index rule.
Earlier jobs lack CPU metadata. Neither host identity nor a causal
effect of precision can be recovered from these pairs of jobs.

跨任务对照为采集后追加。按同一导出和相同输入对齐，只比较小编号在前的块。
先核对前缀和缓存，再逐题核对相邻配对及全部 945 种配对的首选。
这里限定首位无并列的档案，有并列则停止。缺少早期 CPU 记录，不能推断硬件或精度的因果作用。

## Adjacent decisions under a CPU precision setting · 同机精度选项对照

Review 2026-12-27. [ONNX Runtime quantization](https://onnxruntime.ai/docs/performance/model-optimizations/quantization.html)
and its [session option](https://github.com/microsoft/onnxruntime/blob/v1.32.0/include/onnxruntime/core/session/onnxruntime_session_options_config_keys.h)
describe saturation and a precision path. Our 3B study already varied this
option on two inputs. Here we test whether this intervention changes the
**same adjacent decision** in two fresh-process contrasts per Linux job on
all 200 Qwen INT8 calibration items, after observing historical drift.
No changes to the held-out study, cutoffs or tests.

Run two independent jobs, retaining both regardless of CPU or outcome.
Within each job launch four separate processes in A B B A order.
A leaves the session at default. B sets session.x64quantprecision to 1.
Keep the export, tokenizer, 5/1 threads, cohort, input order and CPU provider
fixed. Each process evaluates the same 200 items in their original order.
One prefix, five adjacent pairs (AB CD EF GH IJ, reversed call order on
even indices, never swap rows) and a first-pair repeat cost seven calls.
That gives 5,600 model calls per job. Keep the separate safe and extreme
integer product controls. Record CPU model and selected flags only.

Compare 0:1 and 3:2 as setting contrasts, 0:3 and 1:2 as repeat controls.
Record changes to prefix logits and cache digests, letter and newline
components, and exact top sets. Count ties and whether both A runs agree,
both B runs agree and the two answers differ on the same item. Separately
compare each process with both historical forward blocks (adjacent pairs
only). Same decisions need not imply identical scores. Process history and
other differences can remain. An option may have no effect on a host.
Neither an isolated product nor a matching answer identifies a kernel.

在每个 Linux 任务内用四个新进程按默认、开启、开启、默认的顺序测量。
同一批 200 道校准题，固定相邻搭档，保留并列、负结果和同设置复测差异。
分别核查两轮都随设置改变的题、各阶段分数与历史档案。单个乘法对照不能
判定语言模型内部的算子路径。题面、答案、模型文件、目录和主机标识均不入库。

### Can independent re-pairing yield agreement? · 各自重配后能否一致

Post hoc follow-up to ORDERED.md. The existing calibration comparison
holds the matching fixed. Here each archived job can independently choose
any of its 945 forward matchings. For each item form both sets of attainable
winners. Record disjoint sets and different singleton sets. Where adjacent
winners differ, partition the items into no possible agreement, changes to
just one job suffice, or both jobs must change. Return one witness when
agreement is possible. Report same-matching agreement separately.

Also combine the earlier letter scores with the later newline scores and
vice versa for the adjacent pairs only. Count which of the two single
substitutions recovers the later choice on changed items. Reject top ties in
this specific diagnostic. These mixtures are algebraic, not new inferences.
Verify observed and mixed sums exactly. Use only the same three historical
calibration contrasts. No key joins, no new questions or new model calls.

分别枚举两轮可达的首选集合。区分各自重配仍不相交、只需一轮改变、两轮都须
改变。另做固定相邻配对的字母项与换行项互换，只解释已存分数的运算结果。

### Replay the two adjacent jobs · 两组同机对照复算

Bind both complete Linux jobs to the collection revision, artifact digests
and exact bytes. Replay four fresh processes in each job and require eight
distinct process IDs, complete coverage, validated controls and a separate
summary for each job. Keep the earlier and ordered archives fixed and
compare only the five adjacent pairs in their forward order. Retain score
changes even when the top set does not change. No pooling, exclusions or
changes to the primary evaluation.

核对两份完整档案与首次采集的提交、工件摘要及文件字节。八个进程各自绑定
原始输入和运行条件。每个任务分别复算两组设置差异与两次同设置复测。

Exploratory addition after both jobs completed. Compare like process
slots between jobs on the same input order. Require exact agreement of
prefix and cache digests, all label and newline scores, per-candidate
output digests and winner sets with the archived contrast counts.
追加核对两台机器同序号进程的分数及摘要，按进程分别报告。

## What if just one pair runs separately? · 拆一对的复核

29 December 2026. [Abbas et al. §6 and implementation details](https://arxiv.org/html/2611.32848v1)
test changes of batch layout including scoring options individually.
[Our earlier check](SOLO-REACHABILITY.md) compares the all-single and
all-pair decisions. On the same public primary rows, extend the fixed-score
analysis to every mixture of singletons and canonical pairs. Post hoc,
separate from the original study. No change to its lock or test family.

Keep the adjacent winner t (smallest index on ties). For each number p of
pairs from 0 through 5, report the minimum lead of t against its strongest
rival using exact binary64 component sums. Supply a full attaining schedule.
A negative value is a strict loss. Count zero separately. Compare using
the two pure endpoints against all 9,496 schedules per question. Count
additional strict losses with both endpoints strictly positive, tighter
margins and misses after also splitting any one adjacent pair. Use both
primary archives, 1,000 rows per export, no keys. Validate against direct
enumeration and include a synthetic tie and a hidden loss. The comparison
measures coverage on fixed scores, with no serving, frequency or accuracy
claim. No claim that splitting a batch is new.

Separate live check selected after replay. The two hidden cases 271 and 416
share a witness. Include both and their two immediate neighbors each.
Two Linux jobs, one fresh Qwen INT8 process each, fixed model, input,
thread settings and tokens. Lane 1 takes 270,271,272,415,416,417 in order,
lane 2 in reverse. In each item first measure a 57-call table with the
original heldout.measure protocol. Then run P M S S M P (lane 1) or
S M P P M S (lane 2). Each layout takes a new prefill. P is AJ BC DE FG HI.
M is AJ BC D E FG HI. S is A through J singly. Each item costs 105 calls.
Check shared scores and logit digests against that lane's table and keep
all disagreements. Report winners, ties and signed leads against the same
lane's adjacent winner. Compare to the historical records separately.
A disagreement is a result. Reject a missing or corrupted record. Preserve
all lanes regardless of outcome. Do not include raw prompts, answers,
machine identifiers, filenames from hosts or weights in any artifact.
These selected cases cannot estimate prevalence or isolate a kernel.

历史数值事后分析。逐题按配对数量分层，复核最差领先值与见证。比较全单条、
全部配对两端与允许混合时的结果。严格落败与并列分开统计。Linux 实验另计，
仅复测两道已知反例和各自前后题，分别报告两次独立进程的真机调用。每个布局
从新的前缀计算开始，保留不一致记录，不据此推算线上发生率或改写主实验。

## Split receipts and execution order · 两次记录与顺序对照

The first [two jobs](https://github.com/zaki-zzz/Veritas-Context-Lab/actions/runs/52479571373)
conflate a change of host with a reversal of both item and layout order.
Archive both complete numerical receipts. Verify their hashes and recheck
all 9,496 partitions on each measured table independently of the solver.
For each case retain the historical reference winner, the fresh adjacent
winner, both pure extrema, the planned layouts and their two repetitions.
Count changed prefixes, caches, label terms, newline terms, logit digests,
ties and winners by lane. Log negative evidence for the full endpoint
criterion even if an individual chosen split still reverses.

Follow-up after both receipts. Keep the same six rows, pinned input files,
INT8 runner and protocol. A means lane 1, B means lane 2. Collect fresh
processes in ABBA on one Linux job, BAAB on a second Linux job, and ABBA on
one Windows job. Each job runs four processes in sequence on one runner,
2,520 calls per job. Keep only the OS family, public CPU model name and
available instruction flags from a short list. No device IDs. Do not
substitute jobs or drop an unfavorable comparison. A host label refers to
a job. Hardware need not differ between jobs.

For each job match by question index. Compare 0 vs 1 and 3 vs 2 for
order, 0 vs 3 and 1 vs 2 for repeatability (zero-based process slots).
Require distinct process IDs. Compare prefixes, caches, 60 label and 600
conditional scores and output digests, adjacent winners and repeated P,
M and S outputs by layout name and occurrence. Keep per-process extrema,
ties, repeat checks and the full reversal criterion. A table has a hidden
loss when both pure minima are strictly positive and a mixed lead is
strictly negative. Report separately whether executing the selected split
beats the adjacent winner and whether P and M choose different winners.
This comparison varies item order and layout order together. It cannot
separate those factors, identify kernels or infer the effect of an OS.

首批两次复测同时更换运行器与调用顺序。追加实验在每个任务内用四个新进程，
两个顺序各跑两次。按题号、布局名及同布局出现次序对齐。保留每组数据，包括
未能复现原现象的记录。题序和布局顺序一起变化，不做操作系统或硬件因果归因。

## Offline comparison page and repeated order receipts · 对照页与顺序复算

Retain all three [jobs](https://github.com/zaki-zzz/Veritas-Context-Lab/actions/runs/52480781799)
from the order protocol above. Pin raw hashes, require 12 distinct processes
and independently recheck each of the 72 table minima at all six pair
counts. Count order and repetition differences within each job separately.
Compare the first A process of each pair of jobs post hoc, matching by
index, input commitment, layout name and repetition. List measured output
differences and declared processor features separately. No causal attribution.

The self-contained page compares the original Windows archive and the
first two Linux jobs only. Display all six cases in both languages.
For each P/M/S layout bind ten displayed scores and the leader margin to
the exact sums of the table or actual execution, checking both executions
against the inferred layout. Validate the payload deterministically and
keep later jobs separate. No browser fetch, prefill or inference needed.

归档三组顺序对照，每个进程的每道题独立枚举六类排法。追加比较不同作业中
首次出现的 A 进程。离线页面只展示历史档与最初两个 Linux 作业。分差按存储
项精确相加后显示，核对六道题、三种布局及两个重复。

Reloading a comparison must keep the selected language, question and
layout. Existing #en and #zh links open 271 with DE split. Store current
selections only in the fragment, for example #en/416/s. Accept only the
six embedded item IDs and the three existing layouts. Keep the default
view available for malformed fragments and when local history writes fail.
No scores, labels or protocol change.

刷新对照页后保留语言、题号与布局。原有语言链接仍打开第 271 题并拆开 DE。
选择只保存在网址片段中。无效参数回到默认视图，本地文件禁写历史时仍可操作。

The replay checks the winning label against the highest displayed score in all
54 item, execution and layout combinations. The archived scores remain fixed.
复算时按六道题、三次记录、三种布局核对全部 54 个首选与分数。

## Which partner counts recover the layout disagreements?

Review 2026-12-31. [Abbas et al.](https://arxiv.org/abs/2611.32848)
report dependence on batch composition. [ORDERED.md](ORDERED.md) already
asks whether answer sets intersect across two pairing runs. Here we keep
the *same* partition on both sides. We compare how much of the disagreement
count can be established from successively more detailed histograms. The
unconditional bound is the usual total variation distance times the number
of layouts. The calculation below is an application of that identity.

Use the six published cases and both original Linux receipts from
[SPLITS.md](SPLITS.md). Match by held-out input, row, and involution.
Reconstruct the exact set of leading labels from the 10 singleton and
45 pair measurements for each of 9,496 layouts. Keep ties as distinct
sets. Each paired observation contributes one mismatch if the sets differ.
Report the count per item and lane alongside the minimum compatible with
the two marginal histograms. Repeat within groups indexed by the partners
of selected labels (a singleton is its own partner). Find the smallest
number of labels whose grouped bound attains the aligned count. Report
all minimizers in label order, including the empty set when sufficient.
Validate against a separate enumeration on the six cases. Keep the
original claim, its units, source review date and raw measurements intact.

选用已发布的六道题及最初两次 Linux 复测。每道题逐一对齐相同的单双混合
布局，比较只看首选频数、再按指定字母的搭档分组、以及直接对齐所得的差异数。
报告能还原差异总数的全部最小分组方案。布局复用分数，不能当成独立样本。

### Can one browser file recover the paired comparison? · 离线逐项复算

Use the same six items and two Linux receipts as the preceding comparison.
The existing [split explorer](split.html) changes a pairing inside one
record. [This viewer](agreement.html) aligns each layout across two records,
then lets the reader discard and recover partner information. It adds no
new inference measurements. Source revision for all three original score
tables per item is [38984b8](https://github.com/zaki-zzz/Veritas-Context-Lab/tree/38984b8b4f0d3ed69cee26e2c5872d91fb848412).

Encode 100 exact two-term scores per item and receipt, in label-major order,
then the common denominator. Store all 101 integers as decimal strings to
preserve them through JSON. Rebuild all 18 tables from the archived inputs
in Python. Check the script and style hashes of the standalone HTML. In
JavaScript enumerate 9,496 layouts per item, retain ties and compare the
two directions before cancellation. Show the count lower bound, aligned
count and their difference using zero, one or two selected labels. The
56 keys suffice for these 12 comparisons. Fail if none is exact. Do not
infer a two-column guarantee on other inputs. Compare all 672 bounds
against Python, including groups without switches and layouts with singles.

浏览器端从整数分数重新比较首选。对每组可以只统计发生变化的排法，因为两边
共同的首选会在相减时抵消。下界达到实际分歧数只说明能还原总数。要找出具体
哪些排法变了，仍要保留两边逐排法对齐的结果。页面使用公开记录，切换语言、
题号和搭档列均在本地完成，无需加载远端数据。

## How many of the original pairs must change? · 原配对最少要拆几对

2026-12-31. Post hoc on the two fixed [primary archives](PRIMARY.md).
For R = AB CD EF GH IJ, fix its winning label t (earliest on a tie).
The cost of a matching M is the number of original pairs missing from M.
At each budget 0, 2, 3 and 4 minimize t's score minus its strongest
rival's score among matchings at or below that cost. Keep a full attaining
matching, preferring lower actual cost on equal margins. Each edge uses
the recorded orientation with the smaller label first. Add the two stored
log components exactly. Ties never count as strict losses.

Compare the 20 single switches from R with a search over compatible
scoring edges. Require identical budget minima and valid witnesses against
all 945 matchings on each of 1,000 items per export. Reject the four-pair
bound on any disagreement with the unrestricted minimum. Report the
smallest budget for a strict loss and for the global minimum separately,
including the subset missed by the original nine rounds. Count replaced
pairs, not live model calls, changed batch rows, time or wrong answers.
The [row-preserving analysis](ROW-EXCHANGES.md) allows a different start.

对两份既有千题归档做事后分析。固定相邻配对的首选，精确并列取靠前字母。
预算按拆掉的原配对数计算。分别找出首次严格落败、达到全局最差分差所需的
最小预算，另报固定九轮漏检子集。逐题穷举全部 945 种排法，核对各预算的
最小分差和见证。允许行位改变，始终按小编号在前读取。结果只描述归档配分。

The offline bilingual budget.html must carry the exact pair endpoint sums
for both exports, enumerate every matching locally using integer arithmetic,
and display the minimum lead and attaining layout for a selected cap.
Default to primary item 79 at cap 4. A cap of 5 includes every layout.
Show the reference target throughout. The Python CLI reports 0, 2, 3, 4
and uses --json for exact fractions. Display rounding never decides a tie.
The page and CLI may choose different equally good witnesses.

离线页面自带两套归档的整数分数，切换题号、导出版本和预算时在浏览器枚举。
默认第 79 题，最多拆四对。选五对可核验全集。命令行按 0、2、3、4 对输出，
用 --json 查看精确分数。若最差值并列，图示和命令行可展示不同的等优见证。

## Paired accuracy decisions · 保持总分的配对检验

Post hoc analysis of the two public primary tables at 1608671a97cedf34f10f3128ad933fde2690bdc2. Compare matched FP32 baseline vs dynamic INT8 on the same 1,000 ten-option MMLU-Pro items. Reuse the canonical 945 layouts and exact score sums. First maximum wins. A common layout applies to every item in both exports. Change exactly two pairs on one subject only, keeping the other thirteen fixed. Count all directed changes and the subset preserving every label's row, then count changes to the nominal one-sided decision among those preserving every subject score on both exports.

For b correct on FP32 only and c correct on INT8 only, compare the inclusive binomial tail with 1/20 by integers. No disagreements gives p = 1. Verify fixed item correctness on FP32 before inferring unchanged absolute scores from unchanged accuracy gaps. Require exact comparison of the shared counts and witnesses to pinned inputs. The offline replay uses aggregates only. A separate source-backed path must reconstruct them from public scores and the pinned test Parquet, with no printed answers, IDs or per-item results.

比较两种报告方式对同一检验判断的区分能力。两份模型各自的分科正确数不足时，单独报告仅一方答对的两个计数。区分全部换组与每个选项批内行号保持不变的子集。网页只读汇总计数，原文档所列冻结主指标不变。换组的计数是事后敏感性检查，不用于择优检验。
