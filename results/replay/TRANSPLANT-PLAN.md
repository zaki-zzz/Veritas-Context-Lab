# A cache intervention on four prompts · 四条提示的缓存干预

Exploratory follow-up to [the fixed-length test](MATCHED-PLAN.md). The first Windows Qwen rows already show changes after several shared digits. Choose **AA** (the first pair where we saw this) and **FF** (the last pair by design, uninspected at selection), both insertion positions, both exports. Report every cell, including no change. Keep these case studies separate from the 68-prompt measurement.

For each prefill schedule run two unmodified trajectories L and R. Immediately before processing shared digit j = 1…9, their caches consist of identical prompt entries, two entries encoding space and two letters, and j−1 earlier digit entries. At **every layer**, form the four combinations of the two letter entries from L or R and all previous digit entries from L or R. Verify prompt caches are identical within the schedule. Process only the current common digit to predict the next digit. Never feed a hybrid result into a later step. Log all four top IDs under each schedule. Compare both unmodified diagonals against the public collector and check that choosing the source of an empty digit block has no effect.

[KV-cache patching](https://github.com/JonasLoos/kv-patching) has been used to transfer behavior between fine-tuned and base models. [CacheBlend](https://arxiv.org/abs/2405.16444) selectively recomputes cached content for retrieval. Here everything is within one fixed CPU export. The endpoint is a change in **agreement across schedules** when one cache region is exchanged. Hybrid caches need not be reachable by ordinary decoding.

## 中文

查看初期 Qwen 记录后追加的探索性对照。选择已经看到变化的首组 AA 和选择时尚未查看的末组 FF，两种插入位置和两款模型均保留。四条提示取自原组，单独报告。

每种读入方式下，两种自然轨迹在读入第 j 个共同数字前的缓存分成三段。核验提示缓存完全相同，交换其后的两个分词位置及此前 j−1 个数字位置，所有层一起换。两块来源各有 L 和 R 两种，一共四种组合。只输入当前共同数字，预测下一位，干预结果不传给下一步。覆盖 j = 1 至 9。两条自然轨迹须与独立采集器一致，第 1 步的数字历史为空，切换来源应没有影响。

缓存交换和重算已有先例。此处在单一导出内部测试两种读入方式的一致性。混合状态不一定能在正常推理中出现。
