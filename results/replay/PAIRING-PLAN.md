# One different partner · 同题换搭档

Plan written before new batch-two measurements. We have seen the [single-branch results](words/) on this exact [grid](WORDS-PLAN.md). Keep all 80 questions, every candidate and all three CPU exports. Use the original five-thread setup, frozen token IDs and weights. Log the last prefix logits and cache hashes against the previous run. No retokenization change, prompt edit or new labels.

Make one prefix call. Copy the same cache into both rows. For each i < j among ten options, feed one word per row in one call and score the following newline, using the smaller index in row 0. Visit the 45 edges lexicographically on odd 1-based questions, in reverse on even ones. Repeat the first edge at the end of each question to check order stability. Retain binary64 log probabilities, output hashes and cache digests. Record any mismatches. Score = shared log P(word) + paired log P(newline | word), summing the stored numbers exactly. Use the full set of maximizers.

* Primary outcome per export is the count of questions with more than one winning set across the 120 ways to match options 0–4 to 5–9. Every schedule uses five batch-two calls. Each candidate stays in its original row. Only its partner changes.
* Also count questions with a strict preference reversal anywhere, varying inclusion of the correct word among winners, ties and any score change. Record a witness swap where possible. Check how often strict reversals exceed 0.000001 nat on both sides.
* Secondary analysis covers all 945 perfect matchings, including row changes. Compare with the [batch-one K](words/) winners separately. A change from K alone cannot establish sensitivity to the partner.

These are correlated counterfactual schedules assembled from 45 measured calls per question. Count 80 questions per export, not 120 or 945 independent trials per question. Two questions share each register and shifts reuse the same words. Repeating one edge checks a subset only. A changed top choice is a scoring outcome on a synthetic grid. This design does not identify an operator or estimate deployment prevalence.

## 中文

已看过同一批题的单条推理结果。新增双行测量前固定方案。沿用全部 80 题、三份模型、分词和 CPU 设置，比较前缀与旧记录的摘要。每题算一次前缀，将同一份缓存复制到两行，十个词两两合算，共 45 对。编号小的放第一行，奇数题按字典序，偶数题逆序，每题最后复跑第一对。分数是共同前缀预测这个词的对数概率加上该词与搭档合算时预测换行的对数概率。用保存的双精度数精确相加，保留全部并列第一。

主指标是各模型有多少题在 120 种固定行号的配对中改变第一名集合。前五个词始终在第一行，后五个始终在第二行，每种方案都用五次双行调用。另计严格换序、正确词进入或退出第一名、并列、分数变化和两端都超过百万分之一纳特的换序。找出可复算的单次搭档互换。另看允许换行号的 945 种配对，单列与旧版 K 的差异。每题只测 45 对再拼出这些方案，分母仍为每个模型 80 题。复跑一对只能抽查，无法定位算子。
