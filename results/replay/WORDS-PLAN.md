# Does a shared cache change the answer? · 共用缓存时，答案还一样吗？

Written before inference on these tables. We know the [digit results](cancel/README.md) and have checked tokenization. The [80 prompts](words/inputs.jsonl) (LF SHA-256 `3ae3db7f34328585ebaafef22fff36144bf1713329fcc669d44d841c2cb3e38f`) come from 40 synthetic English registers covering ten cyclic assignments each for colors, animals, cities and symbols. Ask about the first and last entries separately. All ten options occur in every register. Use every row. Each correct option appears once per domain and position. Treat both questions as paired and the shifts as related. The templates were designed here. This is a fixed diagnostic grid.

For Qwen2.5 0.5B Instruct INT8 and FP32 and SmolLM2 360M Instruct INT8, use the unchanged exports and environment pinned in [words.py](../../veritas/words.py). Batch one, CPU, five intra-op threads. No chat wrapper. Check the tokenizer's native encoding of the entire text. Each completion has eleven common targets, one distinct English word and a line feed. The last item is scored only.

* Full pass per candidate from an empty cache through the word, reading 13 predictive rows. J sums all thirteen log probabilities, S the last two.
* One shared call through the common text, scoring the ten words from one vector. R adds each word's full-pass newline score to this shared word score, as in the previous approximation. K instead adds the newline score from actually feeding that word into the same saved prefix cache. The shared eleven terms cancel on this path. Verify that the prefix state is unchanged after all ten branches.
* For a matched input with no newline target, P uses just the shared vector. J, S, R and K all score the newline. Do not compare P as though its targets were identical.

Primary per export, count prompts where **R versus K changes the maximizing set**. Also report J → S, S → R, S → K and J → K. Count strict pair reversals, changed top sets, ties, correct sole winners, gains and losses. Group by position, domain and paired register. Check whether changes survive requiring both pair margins above 10⁻⁶ nats. For winner sensitivity check unique winners and both top-two gaps above the same threshold. Compare exact rational sums of the saved binary64 log probabilities. No hypothesis tests on correlated pairs. Measure calls and saved context lengths. No latency claims.

Plan 21 calls per question per export, 5,040 total. Alternate ascending and descending candidate order. Log output digests, scores and cache digests. Disclose deviations and failures.

## 中文

此前已看过数字实验和本轮分词结果。新测 40 张英文登记表，每张分别问首行和末行，固定 80 条全用。四个领域各把十个词循环移位十次，每个位置的正确词分布平衡。两道题共享一张表，移位也有关联。原版量化 Qwen、量化 SmolLM2 和全精度 Qwen 均用 CPU 单条推理。

每个答案由 11 个相同目标、1 个候选词和换行组成。J 计完整答案，S 只计最后两项。另做一次共同前向得到十个词的得分，R 加上各自整段推理的换行得分，K 则把每个词分别接入同一份真实缓存，重新算换行。P 只看词，单独报告。主要指标是从 R 改为 K 后，最高分候选集合改变的题数。另核对 J→S、S→R、S→K、J→K 的严格换序、平局、首选、答对和得失，按位置、领域、登记表分组。用保存的双精度数作精确有理数比较，再检查百万分之一的阈值。每条每个导出 21 次前向，合计 5,040 次。记录缓存与输出摘要。
