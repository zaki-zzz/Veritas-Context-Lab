# Which comparison is new here? · 本实验新增哪一组比较？

A next-token result has four cells at one character boundary. The rows are two ways of encoding **identical visible text**. The columns are two ways of reading the **same prompt IDs**. Within each row compare the two greedy choices. Then subtract those two disagreement indicators. For example, [one prefix](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/segment/?en&set=development&m=qwen&row=1&after=1) changes the answer to that comparison, while [the next one](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/segment/?en&set=development&m=qwen&row=1&after=2) does not.

在每个共同字符边界，横向比较同一提示 ID 在整段和分段读入下的贪心选择是否不同，纵向比较同一段文字的两种编码。每一行先得到分歧与否，再把两行的指标相减。例如[给出 C](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/segment/?zh&set=development&m=qwen&row=1&after=1)时两行不同，[给到 C9](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/segment/?zh&set=development&m=qwen&row=1&after=2)时两行都有分歧，差值回到零。

|Work and location · 来源与位置|What that comparison covers · 相关测量|
|---|---|
|[Where is the signal in tokenization space? p. 4](https://aclanthology.org/2024.emnlp-main.230.pdf#page=4)|Considers the probability of canonical and alternative segmentations. We keep two explicit sequences and compare schedule agreement. 该文比较切分的概率分布，这里选定两种切分，再比较读入方式下的一致性。|
|[Broken Tokens? pp. 7, 9](https://arxiv.org/pdf/2506.19004#page=7)|Studies robustness to alternative token sequences and discusses incomplete-token boundaries. Our prompts stay fixed while we supply answer prefixes. 该文讨论非常规切分与不完整 token 边界。本实验固定提示，只改变给定答案前缀的编码。|
|[Retokenization Reveals the Gap Between Semantics and Behavior p. 2, points 1–3](https://arxiv.org/pdf/2611.39274#page=2)|Separates retokenizing a prompt from changing the predicted sequence. We verify the next target ID at every included boundary. 该文区分提示重切分与预测序列重切分。我们对每个保留位置核对下一目标 ID。|
|[KV-Fold p. 5, logit-level verification](https://arxiv.org/pdf/2605.12471#page=5)|Already measures greedy agreement between whole and chunked evaluation. It reports 98.0% agreement in BF16 and full agreement in FP32 on its test. Our quantized CPU rates use different weights, inputs and execution paths. 该文已有整段与分块的一致率测量。模型、精度和执行环境不同，不能直接排名。|
|[SGLang #46259, reproduction and isolation](https://github.com/sgl-project/sglang/issues/46259)|Reports a first-token change for a 1,405-token input split into 1,344 and 61 on a GPU. This is a user report with a reproducer. We did not run that GPU example. 已有人报告固定提示切块导致首个预测改变。这里核对了报告中的条件，未在该显卡上运行。|
|[Grammar-as-a-Drafter pp. 4, 6](https://arxiv.org/pdf/2611.28349#page=6)|The grammar drafter and a masked greedy baseline can emit different tokenizations. We prescribe both histories and keep the next target fixed. 该文比较语法草稿与受限贪心解码。这里显式给定两种历史，并核对下一目标。|
|[Understanding and Mitigating Numerical Sources of Nondeterminism p. 5](https://arxiv.org/pdf/2506.09501#page=5)|Its divergence index locates a first difference. We continue along a common correct character prefix after a disagreement. 该文记录首次分叉，我们在出现分歧后仍提供相同的正确字符前缀并继续测量。|

The linked passages establish prior use of the separate comparisons. In the passages checked we did not find the full paired design above. These are targeted checks, not a determination of priority. Numerical mechanisms remain open because the encoding can change token identities, count and cache positions together.

上述节段已有各项相邻比较。在核对的段落中，尚未发现完全相同的联合设计。这里只做了针对性核查，首发性仍待确认。编码可以同时改变 token 身份、个数和缓存位置，具体数值机制仍需对照。
