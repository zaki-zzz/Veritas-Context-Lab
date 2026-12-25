# Two wrong answers, one useful space
# 两次都答错，换入一个空格后答对

[Prompt, IDs and top three scores / 提示、ID 与前三名分数](space.json) · [Direct decoder / 独立解码](../../veritas/space_case.py) · [Protocol / 原方案](PLAN.md)

**A selected case.** The question asks for the synthetic code attached to archive 51F0F39CA7C9. The code is C9EA6459CB94. With all 259 input IDs together, SmolLM2 copied the archive name. With the last ID processed separately, it immediately ended the first line. Give that second run only the space from the first run and it generates the right code. Give it the next ID as well and it copies the archive name again.

**一个事后选出的例子。** 问题要求找出模拟档案 51F0F39CA7C9 对应的代码 C9EA6459CB94。SmolLM2 整段输入时抄了档案编号，分段输入时第一个输出就是换行。让分段方案只借用整段方案的第一个空格，它随后自行给出正确代码。连第二个 ID 也借用，它又抄回了档案编号。

Here ␠ marks one ASCII space and ↵ marks one newline. The scorer trims the first line before comparing it with the target. 下表用 ␠ 标一个空格，↵ 标换行。评分时取首行并去除两端空白。

|Input chunks / 分段|Forced IDs / 强制输出|Decoded output / 原始输出|Score / 得分|
|---|---|---|---:|
|259|None / 无|␠51F0F39CA7C9↵|0|
|258 + 1|None / 无|↵|0|
|258 + 1|216|␠␠C9EA6459CB94↵|1|
|258 + 1|216, 37|␠51F0F39CA7C9↵|0|

The split run initially ranks newline (198) ahead of space (216), 15.924 versus 15.201. After the forced space, it ranks ID 340 first. That token decodes to a space followed by C, hence the two leading spaces. The full run ranks ID 37 first at this point, which decodes to 5. We forced the emitted ID before checking the stop condition, keeping the recipient's own cache throughout.

分段方案首步换行（198）的分数为 15.924，空格（216）为 15.201。把空格送入下一步后，分段方案首选 340，它对应空格加 C，所以完整输出开头有两个空格。整段方案此时首选 37，对应 5。替换发生在判断停止条件之前，每条轨迹始终保留自己的缓存。

## Is the added space enough? · 提示加空格就够了吗？

We appended a space to the prompt and checked that retokenization preserved the original 259 IDs and appended only ID 216. We then used these same **260 input IDs** in four schedules. No output was forced. Each run had 31 more decisions available, preserving the original total of 291 positions.

在提示末尾加入一个空格，重分词保留了原来的 259 个 ID，只在最后增加 216。下面四次输入的 **260 个 ID 逐项相同**，没有强制任何输出。各保留 31 步生成空间，输入加生成上限仍为 291。

|Input chunks / 分段|Top ID after 260 inputs / 首选|Score of top ID / 首选分数|Generated text / 生成文本|
|---|---:|---:|---|
|260|37|14.480|51F0F39CA7C9↵|
|259 + 1|37|15.140|51F0F39CA7C9↵|
|258 + 2|340|14.706|␠C9EA6459CB94↵|
|258 + 1 + 1|340|14.457|␠C9EA6459CB94↵|

The two schedules ending in a separate space reproduce the corresponding next-step top three scores and the rest of the generated IDs from the first table. Across these four schedules the answer depends on how the preceding tokens were grouped. A leading space alone is insufficient to predict success here.

把末尾空格单独送入的两种方案，复现了第一张表中相应轨迹的下一步前三名分数和后续全部 ID。即使空格完全相同，这一例的答案仍随前面的切分位置变化。

## Selection and reproduction · 选择与复现

The Ubuntu check used the first 12 pairs in the frozen order, before selecting this example. Nine pairs differed. Among 12 directions with two wrong natural answers, one yielded a correct first line after a single substitution. We chose that case, pair 2 (index 1, seed 2007). Its four original ID streams matched on Windows using a separate decoder loop. All eight rows above were run twice on Windows. Both runs agreed on all recorded fields, including the first two decisions' top three scores wherever available. The extra four schedules are exploratory. These runs reuse a single prompt. The example establishes a possibility. Estimating its frequency requires the full sample.

Ubuntu 先按固定顺序检查前 12 对，其中 9 对有分歧。两条自然输出均答错的 12 个方向中，有一个方向换一步后答对。我们选取这一例，即第 2 对（从零编号为 1，种子 2007）。Windows 另写解码循环复现了前四条轨迹的全部 ID。表中八组在 Windows 上各跑两遍，所有记录字段相同，包括最多前两步的前三名分数。追加四组用于探索。八组都来自同一个问题，不能据此估算总体成功率。

[Prompt boundaries and token healing](https://guidance.readthedocs.io/en/stable/example_notebooks/art_of_prompt_design/prompt_boundaries_and_token_healing.html) describes token splits at prompt boundaries. Here the four padded runs use identical tokenization. [Related work on following a reference path](README.md) motivated recording the actual greedy choice before substitutions. 已有工作讨论提示边界的分词问题及沿参考序列测试。本例固定加空格后的分词，改变切分位置，逐步记录原始预测。

Use the [pinned files and CPU versions](../family/README.md). The first command checks saved records offline. The second runs the model. 第一条命令离线核对数据，第二条从模型重新生成。

~~~sh
python -m unittest tests.test_space_case
python -m veritas.space_case --qwen QWEN --smol SMOL
~~~

AI assisted with design, code, execution and writing. 设计、代码、运行和写作使用 AI 辅助。
