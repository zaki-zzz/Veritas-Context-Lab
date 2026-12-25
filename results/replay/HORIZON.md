# After one swap, how long do both directions agree?
# 换掉一个 token，两个方向能各自跟对多久？

[Paired counts and zero-based row numbers / 配对计数和从零开始的行号](horizon.json) · [Code / 复算](../../veritas/replay_horizon.py) · [Trajectories / 逐步数据](README.md)

On the **same 29 Qwen prompts**, both directions predicted the next ID correctly against their respective references on 22 prompts. On 11 of those 22, at least one direction diverged again within eight predictions. A one-step check would miss every one of these later differences.

固定 **29 条 Qwen 提示**。互换首次分歧的 token 后，22 条提示在两个方向上都跟对了各自参考序列的下一步。其中 11 条在随后七步内至少有一个方向再次分歧。只检查下一步会漏掉这 11 条。

|Fixed prompts / 固定提示|Next 1 / 第一步|Through 2 / 前两步|Through 4 / 前四步|Through 8 / 前八步|
|---|---:|---:|---:|---:|
|Qwen|22/29|22/29|18/29|11/29|
|SmolLM2|19/22|16/22|13/22|13/22|

## What counts as a match? · 怎样算跟对？

Each natural sequence must have eight IDs left after the first difference. Each schedule takes the other schedule’s ID at that difference and then generates freely. We exclude the forced position. A pair scores one only if **both** runs match their respective donor IDs through the chosen window. A free run that stops too early fails. An observed terminal ID counts. We make no prediction beyond the 32-step cap. A donor can be wrong about the requested code.

两条自然序列在首次分歧后都要至少剩八个 ID。两路各借用对方在分歧处的 ID，接着自由生成。强制换入的那一步不计。**两个方向**都逐项匹配各自参考才记一条。自由生成提前结束算失败。观测到的终止 ID 参与比较，32 步上限之外不作推断。参考答案本身也可能是错的。

## What changes with eligibility? · 改变入选条件会怎样？

Requiring just one prediction after the swap admits 49 Qwen pairs and 28 SmolLM2 pairs. Only **13** input texts qualify on both exports. On those shared inputs, 9 and 10 respectively match the next token both ways. At eight steps only four inputs overlap, with one success on each export. The tokenizers differ. These small, selected intersections cannot rank model families.

如果只要求换完还能预测一步，Qwen 有 49 对，SmolLM2 有 28 对。两者都符合条件的输入文本仅 **13 条**，其中分别有 9 条和 10 条在双向都跟对下一步。要求八步时只剩 4 条共同文本，两边各有 1 条成功。分词器也不同，无法据此给模型家族排名。

This exploratory analysis reuses the existing 1,064 generations. The fixed cohort holds the prompts constant across columns within an export. The prompts reuse codes and seeds, so we report counts without treating them as independent observations. Run `python verify_results.py` from the repository root to validate pairings and recompute every cell.

这是对已有 1,064 次生成的探索性复算。表中每一行的提示集合固定，提示之间共享代码和种子，只报告观测计数。在仓库根目录执行 `python verify_results.py` 可核验配对关系并复算全表。
