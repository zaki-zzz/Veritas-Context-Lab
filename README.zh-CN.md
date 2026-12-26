# Veritas Context Lab · 上下文与推理可靠性实验

[English](README.md) · [交互图表](https://zaki-zzz.github.io/Veritas-Context-Lab/results/) · [实验记录](results/README.md)

[**换个搭档，第一名会变吗？**](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/pairs/?zh&row=5) 十个候选，五次调用。固定题面和行号，只换一起计算的词，本机 Windows 上量化 Qwen 有 **21/80** 题换了第一名，量化 SmolLM2 有 **10/80** 题。第 5 题可以切换到 Ubuntu 复测和逐行量化版本。[检查自己的分数表](results/replay/pairs/TOOLS.md) · [原始数据与对照](results/replay/pairs/README.md)

[**一个换行符能改变多少答案？**](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/words/?zh&model=smol&row=6) 固定候选词得分，只用缓存重算结尾换行分，量化 Qwen 有 31/80 题、量化 SmolLM2 有 20/80 题换了首选。全精度 Qwen 为 0/80。[原始数据与对照](results/replay/words/README.md)。

[**相同的 11 个 token 能约掉吗？**](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/cancel/?zh&row=1&pair=46) 固定模型输出，只去掉共同项的得分，Qwen 有 4/68 条、SmolLM2 有 1/68 条提示改变了首选末位。Qwen 的第一条例子从 4 改选 6。[数据与对照](results/replay/cancel/README.md)。

[**只移动一处分词边界，九位数字后还会有影响吗？**](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/equal/?zh&mask=4) 在 Qwen 上保持文字、token 数和目标相同，612 个后续位置中有 28 处改变了两种读入方式的一致性。点击 AA 切换缓存来源，查看一条具体预测。[实验设计与数据](results/replay/equal/README.md)。

[**平均值几乎没变，26 个位置却变了**](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/segment/?zh&set=fresh&row=30&after=3) 换一批提示，Qwen 的同文换码差值从 +2.551 变为 −0.011 个百分点。在 492 个共同位置中，14 处新增分歧，12 处消失。[原始数据与方法](results/replay/segment/README.md)。

[**答案前加个空格有影响吗？**](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/format/?zh) 给定正确前缀，Qwen 整段与分段输入的下一步分歧率从 3.801% 升至 4.751%。SmolLM2 的全部变化来自[第 90 条提示](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/format/?zh&row=90)。[960 条条件预测轨迹与复算方法](results/replay/format/README.md)。

[**换完能一致多久？**](results/replay/HORIZON.md) 固定同一批 29 条 Qwen 提示，22 条在两个方向上都跟对了下一步，连续八步都跟对的有 11 条。

[**只换一个 token，后面能自己恢复吗？**](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/?zh) 换入对方第一个不同的 token 后，在仍需继续预测的方向中，Qwen 有 **55/130** 完整复现参考序列，SmolLM2 有 **63/86**。[查看全部 292 个方向和 76 次直接停止](results/replay/README.md)。

[**两次都答错，换入一个空格后答对**](results/replay/SPACE.md) 在一条 SmolLM2 提示上，借用第二个 token 又回到错误答案。另用完全相同的 260 个输入 ID 做四组切分对照。

[**两台 CPU 的输出一致吗？**](results/family/LINUX.md) Windows 和 Ubuntu 上 240 条 SmolLM2 输出共 2,738 个生成 ID，按输入和切分方案排序后，完整序列的摘要一致。[复核自己的结果](veritas/host_tokens.py)

[**两路答案从哪一步开始不同？**](https://zaki-zzz.github.io/Veritas-Context-Lab/results/family/?zh) [方法与数据](results/family/README.md) 复用 120 条原文，两个模型只在其中 5 条上同时发生正误翻转。所有正确答案都在 14 步内结束。赶在任意一边结束前就出现分歧的，Qwen 有 11/18，SmolLM2 有 12/24。

[**20 个新种子，检验 14 步规则**](https://zaki-zzz.github.io/Veritas-Context-Lab/results/holdout/?zh) 比较前 14 步，120 对新输入中的 18 次正误翻转全部被发现。另外 68 对正误未变也触发了警报。 [方案与数据](results/holdout/README.md)

[**后文能改变前面的预测吗？**](results/scale/README.md) 替换末尾 16 个 token，120 条输入的前缀分数全部改变，其中 3 条首选改变。只用前缀估计量化参数后，两项都降到零。

[**答案从第几步开始不同？**](https://zaki-zzz.github.io/Veritas-Context-Lab/results/boundary/?zh) 只看首个 token 漏掉了 13 次正误翻转中的 12 次。拖动滑块，查看多比较几步会增加多少警报。[数据与实验方法](results/boundary/README.md)

把同一串 246 个输入 token 一次送完，或者先送 245 个，再用缓存补最后一个，模型还会给出同一答案吗？

在一组固定的 ONNX 实验里，120 对输出中有 77 对生成序列不同，13 对的答案正误发生变化。完整输入答对 29 道，分段答对 36 道，其中 3 道由对变错，10 道由错变对。[逐对数据与复现](results/prefill/README.md)

已有研究比较了[前缀缓存与量化](https://arxiv.org/abs/2609.04748)和[推理配置差异](https://arxiv.org/abs/2506.09501)。本项目提供单模型、固定输入、明确切分位置的配对记录，可以追踪哪一条输出、哪一种停止事件和哪项评分发生了变化。

## 离线试用

使用 Python 3.10+ 在仓库根目录执行。以下命令只需标准库，合成样例用于熟悉报告。输出文件必须是新路径。

~~~sh
python -m veritas fixture --variant baseline -o baseline.jsonl
python -m veritas fixture --variant candidate -o candidate.jsonl
python -m veritas report candidate.jsonl --baseline baseline.jsonl -o report.html
python -m veritas compare baseline.jsonl candidate.jsonl -o changes.json
~~~

打开 `report.html` 查看逐条变化。想核查前面的研究结论，可运行以下命令。

~~~sh
python -m veritas.prefill_audit
python verify_results.py
python -B -m unittest discover -v
~~~

[输入固定对照](results/matched/README.md) · [预留空间](results/headroom/README.md) · [答案长度](results/width/README.md) · [生成上限](results/budget/README.md) · [分段处理](results/prefill/README.md)。多项实验复用了同一批提示，样本量按具体对照计算。

## 接入本地 llama.cpp

先启动兼容的本机服务，确认上下文容量和输出预算适合自己的设备。以下网格运行 45 次。客户端只接受本机回环 HTTP，忽略代理并拒绝重定向。

~~~sh
python -m veritas run --url http://127.0.0.1:8080 --label "local build A" --lengths 2048,8192,32768 --positions 0,10,50,90,100 --trials 3 --seed 42 --max-output 32 --timeout 120 -o run-a.jsonl
python -m veritas report run-a.jsonl -o run-a.html
~~~

每个试次从种子生成一条目标记录、一个 12 位十六进制答案及干扰记录。位置表示目标之前填充内容的百分比。程序先分词，再直接提交整数 ID 数组，保留完整输入的长度与摘要。每个案例完成后写入一条 JSONL。温度为零，遇换行停止。

## 读懂结果

| 标记 | 依据 |
|---|---|
| error | 构造、网络、解码或流式响应失败 |
| truncated | 服务明确报告发生截断 |
| input_shortfall | 服务报告的输入数量低于提交数量 |
| unverified | 数量超出提交量，或缺乏可用的完整输入证据 |
| hit | 输入证据完整，去除两端空白后区分大小写精确命中 |
| output_limit | 未命中，服务报告达到生成上限 |
| miss | 输入证据完整，未命中且未报告输出上限 |

检索率只计入 hit 和 miss。单凭答错无法判断输入被截断。首 token 时间从发出请求计到首个含 ID 或非空内容的事件。端到端吞吐量包含输入处理，解码吞吐量使用服务器报告的解码时间。没有足够证据的指标留空。

## 比较两个版本

换一个标签和文件名重复相同网格，再运行以下命令。

~~~sh
python -m veritas compare run-a.jsonl run-b.jsonl --tolerance-pct 15
python -m veritas report run-b.jsonl --baseline run-a.jsonl --tolerance-pct 15 -o comparison.html
~~~

配对要求案例编号、输入摘要、预期答案和生成上限一致。命中变未命中、失去评分资格、首 token 等待时间增长或端到端吞吐量下降超过阈值，都会标记为退化。默认阈值为 20%，上例设为 15%。查看单条记录时留意计时噪声。

实验设计、开发、运行、分析与写作使用 AI 辅助。
