# Veritas Context Lab

**同一道题，只换一换哪些选项一起送进模型，首选会变吗？** 用已记录的分数，逐组回放不同配对下的结果。

**[回放第 62 题](https://zaki-zzz.github.io/Veritas-Context-Lab/stability/?lang=zh&item=62)** · [全部实验](https://zaki-zzz.github.io/Veritas-Context-Lab/results/) · [离线使用](stability/README.md) · [English](README.md)

**[两次都选 I，换个搭档 J 能赢吗？](https://zaki-zzz.github.io/Veritas-Context-Lab/transfer.html?lang=zh&item=76)** 回放第 76 题，跳到最小分差。[为什么固定九轮漏掉全部 15 种反例](TRANSFER.md#中文)。

**[两个模型的准确率都没变，配对检验会变吗？](https://zaki-zzz.github.io/Veritas-Context-Lab/threshold.html#zh)** 只改一科的两对搭档。[复算 264,600 次有方向的调整](PAIRED-THRESHOLD.md#中文)。

在 Qwen INT8 校准集第 62 题中，固定九轮覆盖了所有两两组合，B 每轮都保持领先。把十个选项分成五对，共有 **945** 种分法，其中 **135** 种让 B 落败。点一个方块就能看到谁赢了。

[![第 62 题的第 235 种配对中，C 超过了 B。这种配对不在固定九轮内。](62-zh.png)](https://zaki-zzz.github.io/Veritas-Context-Lab/stability/?lang=zh&item=62)

回放复用 45 对实测分数。这些计数只描述一道校准题，不能推断线上发生率或模型准确率。[计数方法](FREQUENCY.md) · [1,000 道留出题](PRIMARY.md)

[一键复算对照结果](SPEC.md) · Python 3.10+ · `python reproduce.py` · [最坏配对实验](MATCHING.md)

[至少拆几对，首选才会输？](PAIR-BUDGET.md#chinese) · [试第 79 题，先拆三对，再拆四对](https://zaki-zzz.github.io/Veritas-Context-Lab/budget.html#zh/79/qwen/3)

[945 种配对都选 A，只拆开 DE 却选了 E](SPLITS.md#chinese)。[切换布局，比较两次复测](https://zaki-zzz.github.io/Veritas-Context-Lab/split.html) · [同机顺序对照](SPLITS.md#within-job-check)

[第 415 题只少赢了 160 次，为什么有 2,144 种排法换了首选？](AGREEMENT.md#chinese) · [打开交互复算](https://zaki-zzz.github.io/Veritas-Context-Lab/agreement.html#zh)

[最新配对换序交互图 (`v0.21`)](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/pairs/?zh&row=5) · [`llama.cpp` 评测方案](STUDY.md)

<details>
<summary>更多实验 · 配对、行序与 CPU 复测</summary>

[只把一对候选换行，结果会变吗？](ORDERED.md) 同一批 200 题，三套 CPU 配置各测 9,000 对，换行前后完整输出摘要均一致。另附两个行序会影响结果的合成对照。

[同一张表上的 945 种配对全部同意，换个任务却选了另一个答案。](CPU-REPEAT.md) 用 `python -B -m veritas.cpu_evidence` 复算两道题的 40 张表。

[B 一直和 A 同批，为什么还是输了？](ROW-EXCHANGES.md) 第 100 题只交换另外两对搭档。运行 `python -m veritas.row_exchanges --item 100` 查看两套配对和分数。

[逐题复算 14 次回退分歧](https://zaki-zzz.github.io/Veritas-Context-Lab/fallback.html) · [另存离线网页](https://raw.githubusercontent.com/zaki-zzz/Veritas-Context-Lab/main/fallback.html)。试试第 473 题，B 无法同时与 D 和 C 配对。

[1,000 道留出题主轮结果](PRIMARY.md) · INT8 有 503 题可严格落败，固定九轮漏掉 104 题。精确边距比独立极值少回退 14 题。

[945 套配对全都一致，为什么和单条推理不同？](SOLO-REACHABILITY.md) 第 468 题的全部配对都选 B，单条推理却选 C。

[200 道真实校准题](CALIBRATION.md) · 离线复算每题 945 种调度。

[换了选项，答对了吗？](CHOICE-COVERAGE.md) · 104 道校准题的首选可变，其中 82 道始终答错。

[两套配置只共同漏了 1 题](SMOL-CALIBRATION.md) · 同一批 200 道题，固定九轮在 Qwen 上漏掉 27 道严格落败，在 Smol 上漏掉 10 道。

[Llama 3.2 3B 的 200 题校准实测](LLAMA-CALIBRATION.md) · 34 题能落败，九轮漏检 7 题。两道重复样例的 945 套配对在各次运行内都选同一项，跨运行首选却都变了。

[落败有多常见？九轮漏掉的 27 道校准题占全部落败组合的 2.97%。](FREQUENCY.md)

[测遍每对为何仍会漏检？六候选反例与三、四人批次](BATCHES.md)

[同一批次能否同时达到各层最大值？](LAYER-TRACES.md)

</details>

## 核心实验发现（点击即可在浏览器免安装交互回放）

### 一、批处理配对、计分起点与 INT8 量化尺度敏感性（对比 FP32 零翻转基线）

| 实验专题 | 受控单一变量 | 固定题面上的实测翻转结果 | 交互回放与复算数据 |
|---|---|---|---|
| **同批搭档换序**（`v0.21`） | 每题 10 个候选词分 5 次调用，固定题面与行号，仅交换同次计算的搭档词 | Windows 本机 **Qwen INT8 有 21 / 80 题**换了第一名，**SmolLM2 INT8 有 10 / 80 题**换第一名，而 **Qwen FP32 为 0 / 80**；第 5 题可对比 Windows、Ubuntu 与逐行投影差异 | [交互回放 →](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/pairs/?zh&row=5) · [数据](results/replay/pairs/README.md) · [自测分数表](results/replay/pairs/TOOLS.md) |
| **结尾换行符重算**（`v0.20`） | 固定候选词本身得分，仅切换整段前向与共用 KV 缓存分支重算末尾 `\n` 得分 | **Qwen INT8 改变 31 / 80 题**首选，**SmolLM2 INT8 改变 20 / 80 题**，**Qwen FP32 为 0 / 80** | [交互回放 →](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/words/?zh&model=smol&row=6) · [数据](results/replay/words/README.md) |
| **共同前缀项相消**（`v0.19`） | 固定模型输出轨迹，仅调整计分起点去掉相同的 11 个共同 token 得分 | Qwen 在 **4 / 68 条**、SmolLM2 在 **1 / 68 条**提示上改变了首选数字（如首例 `4 → 6`） | [交互回放 →](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/cancel/?zh&row=1&pair=46) · [数据](results/replay/cancel/README.md) |
| **后文改变前文量化分数** | 仅替换输入末尾 16 个 token，检查**前文位置**的预测分数向量 | **120 / 120 条**输入的前缀分数全部改变（其中 **3 / 120** 首选改变）；改为仅用前缀估计量化参数后，两项均降至 **0 / 120** | [实验方法与数据 →](results/scale/README.md) |

### 二、分段预填充（`246` vs. `245 + 1`）与分词边界漂移

| 实验专题 | 受控单一变量 | 固定题面上的实测翻转结果 | 交互回放与复算数据 |
|---|---|---|---|
| **末位 Token 分段送入** | 同一串 246 个输入 ID 一次送完 vs. 先送 245 个再用缓存补最后 1 个 | 120 对输出中 **77 对生成序列不同**，**13 对答案正误翻转**（3 道由对变错，10 道由错变对）；仅查首 token 会漏掉 13 次翻转中的 12 次 | [分段报告](results/prefill/README.md) · [分歧步数滑块 →](https://zaki-zzz.github.io/Veritas-Context-Lab/results/boundary/?zh)（[数据](results/boundary/README.md)） |
| **移动一处分词边界**（`v0.18`） | 保持文字、token 总数与目标相同，仅移动一处分词边界 | 在 Qwen 后续 612 个位置中，有 **28 处**（最远跨越九位数字后）改变了两种读入方式的一致性 | [交互回放 →](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/equal/?zh&mask=4) · [数据](results/replay/equal/README.md) |
| **均值掩盖的双向翻转** | 在新一批 492 个匹配位置上检验同文换码平均分差 | 平均差值跌至 `−0.011` 个百分点（看似无影响），实则掩盖了 **26 处双向翻转**（14 处新增分歧、12 处消失） | [交互回放 →](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/segment/?zh&set=fresh&row=30&after=3) · [数据](results/replay/segment/README.md) |
| **前导空格与单 Token 纠偏** | 在答案前加一个空格，或换入对方第一个分歧 token | 加前导空格使 Qwen 分歧率由 `3.801%` 升至 `4.751%`；换入首个分歧 token 后，Qwen 有 **55 / 130**、SmolLM2 有 **63 / 86** 方向完整恢复参考序列 | [前导空格 →](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/format/?zh)（[数据](results/replay/format/README.md)） · [单步换入 →](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/?zh)（[数据](results/replay/README.md)、[持续长度](results/replay/HORIZON.md)、[空格案例](results/replay/SPACE.md)） |
| **跨主机一致性与 14 步规则** | 对比 Windows 与 Ubuntu CPU 输出摘要，并在 20 个新种子上盲测 | SmolLM2 的 240 条输出（共 **2,738 个生成 ID**）跨双平台摘要完全一致；前 14 步检查在新样本上抓出全部 **18 / 18** 次正误翻转（另触发 68 次正误未变警报） | [双平台核对](results/family/LINUX.md)（`veritas/host_tokens.py`） · [模型对比 →](https://zaki-zzz.github.io/Veritas-Context-Lab/results/family/?zh)（[数据](results/family/README.md)） · [新种子盲测 →](https://zaki-zzz.github.io/Veritas-Context-Lab/results/holdout/?zh)（[数据](results/holdout/README.md)） |

### 三、`llama.cpp` 长上下文精确检索与生成槽位余量

- **预分词整数数组防重分词漂移**：客户端预先分段取回 Token ID 并直接提交扁平整数数组，精确测量 12 位十六进制取回码在 `0%–100%` 不同深度下的命中率与流式吞吐：[24 次试跑演示](https://zaki-zzz.github.io/Veritas-Context-Lab/)（[PILOT.md](PILOT.md)） · [360 次主实验与 180 次复现](STUDY.md) · [全部实验导航](https://zaki-zzz.github.io/Veritas-Context-Lab/results/)（[results/README.md](results/README.md)）。
- **输出上限与预留空间对照**：[10 与 32 token 输出上限](results/budget/README.md) · [答案词元宽度](https://zaki-zzz.github.io/Veritas-Context-Lab/results/width/)（[数据](results/width/README.md)） · [300 次槽位余量配对](https://zaki-zzz.github.io/Veritas-Context-Lab/results/headroom/)（[数据](results/headroom/README.md)） · [60 组固定输入对照](https://zaki-zzz.github.io/Veritas-Context-Lab/results/matched/)（[数据](results/matched/README.md)）。

---

## 30 秒离线试用（仅需 Python 3.10+ 标准库）

无需 `pip` 安装任何第三方依赖，直接生成合成基线与候选结果并输出独立 HTML 对比报告（合成候选中故意包含退化用例，`compare` 会按预期返回退出码 `1`）：

```sh
python -m veritas fixture --variant baseline -o baseline.jsonl
python -m veritas fixture --variant candidate -o candidate.jsonl
python -m veritas report candidate.jsonl --baseline baseline.jsonl -o report.html
python -m veritas compare baseline.jsonl candidate.jsonl -o changes.json
```

运行内置实验核查器与单元测试套件：

```sh
python -m veritas.prefill_audit
python -B -m unittest discover -v
```

---

## 接入本机 `llama.cpp` 服务

仅 `veritas run` 会发起网络请求，且严格限制为本机数字回环地址（`127.0.0.1` / `[::1]`，忽略代理环境变量并拒绝重定向）。启动开启了 `/tokenize` 与 `/completion` 的本机 `llama.cpp` 服务后执行：

```sh
python -m veritas run --url http://127.0.0.1:8080 --label "local build A" \
    --lengths 2048,8192,32768 --positions 0,10,50,90,100 \
    --trials 3 --seed 42 --max-output 32 --timeout 120 -o run-a.jsonl
python -m veritas report run-a.jsonl -o run-a.html
# 换配置跑出 run-b.jsonl 后对比：
python -m veritas compare run-a.jsonl run-b.jsonl --tolerance-pct 15
```

## 输入证据与结果判定标准

单凭模型答错不能推断上下文被截断。Veritas 结合服务端原生终止事件报告的 `evaluated_tokens` 与 `truncated` 按序严格归类（仅 `hit` 与 `miss` 计入有效检索率分母）：

| 标记 | 判定依据 |
|---|---|
| `error` | 构造、本机回环连接、解码或流式响应失败（含缺少原生结束事件） |
| `truncated` | 服务端明确报告发生上下文截断（即使碰巧猜中答案也归入此类） |
| `input_shortfall` | 服务端报告的实际评估 token 数低于提交数组长度 |
| `unverified` | 报告数量超出提交量，或缺少完整输入证据 |
| `hit` | 完整输入证据确认 + 去除首尾空白后区分大小写精确命中 12 位目标码 |
| `output_limit` | 完整输入证据确认 + 未命中且服务端报告达到生成长度上限 |
| `miss` | 完整输入证据确认 + 未命中且未达到生成长度上限 |

**怎样判断翻转？** [MMLU-Pro 千题实验](PRIMARY.md)把带前导空格的选项字母和其后的换行符一起计分。改变配对后，只有其他选项的分数严格超过初始首选，才记为落败。[评测方案](EVALUATION.md)列出了初始配对和并列处理规则。判断答题是否正确还要核对标准答案。

合成输入的预填充实验比较固定输入在特定运行环境下的贪心解码结果。计数只适用于实测配置。相关研究见 [arXiv:2609.04748](https://arxiv.org/abs/2609.04748) 和 [arXiv:2506.09501](https://arxiv.org/abs/2506.09501)。
