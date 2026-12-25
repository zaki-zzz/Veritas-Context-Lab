# Move a single boundary · 只移动一处分词边界

Written before collecting predictions. [Previous design and related work](segment/RELATED.md). A new question is whether a change in agreement can persist when both histories occupy the same number of cache positions. The earlier B and C sequences could differ in length.

1. Test all 36 ordered pairs XY of A through F in alphabetical order. For each export require single IDs spelling space, space+X, Y, and XY. Keep the intersection. The vocabulary check excludes EB and FB on SmolLM2. Use seed 4101 plus the zero-based index among **all** 36. Append ten decimal digits, the last ten of the integer represented by digest([seed,1,"digits"]), zero padded.
2. Use the archive builder with that code in place of the target answer. Insert it at the start or midpoint of the available padding. Use 246 Qwen prompt IDs and encode their exact decoded text for SmolLM2. Keep the previous quantized CPU exports and libraries.
3. Supply L = [space+X][Y] or R = [space][XY] and then the same ten single-digit IDs and newline, one token at a time. For each path prefill the prompt in full or split off its final token, starting with an empty cache. Log greedy choices before forcing each ID. Check spelling, next target IDs, cache lengths and identical initial choices within schedules.
4. At each digit prediction compare full and split choices within each spelling. Count a change when this yes/no comparison differs between spellings. Primary outcome per export is the fraction of changed comparisons **after one through nine common digits**. Show L-only, R-only, both and neither, prompts and seeds affected, and the range when omitting each whole seed. Report the very first digit separately because the immediately preceding ID differs. Every prompt contributes nine later positions. Also report the signed L minus R rate. No significance threshold or direction.
5. A cross-spelling change in chosen ID may leave schedule agreement unchanged. Count these separately. Test all eligible cases, including ties. These conditional predictions measure sensitivity to the chosen IDs at fixed length. They do not measure free generation or identify a particular numerical operation.

## 中文方案

采集前写定。旧样本中的两种分词可能占用不同数量的缓存位置。这里固定文字、token 数、位置和下一目标，检验两种读入方式是否仍会从一致变成分歧或反过来。

- 按字典序枚举 A 至 F 的 36 对字母。要求两个导出都能用单个 ID 表示空格、空格加 X、Y、XY。词表检查排除 SmolLM2 的 EB 和 FB。种子取 4101 加原始零基序号，用上文摘要整数的末十位十进制数字补足答案，每个答案放在填充区开头和中间各一次。
- 提示固定为 246 个 Qwen ID，SmolLM2 读入相同文字。沿用此前量化 CPU 导出与依赖。每条轨迹从空缓存开始，整段或单独拆出最后一个提示 token。分别提供 [空格X][Y] 与 [空格][XY]，再逐个提供相同的十个数字和换行，每步记录强制前的贪心选择。
- 每种编码内部比较两种读入方式。主要指标为已经给出 1 至 9 个相同数字后，分歧状态变化的比例。每条提示恰好贡献九个位置。另报四格计数、涉及的提示与种子、逐种子剔除范围及 L 减 R 的分歧率差。首个数字前的最后一个 ID 不同，单独报告。另查 ID 改变但一致性状态未变的情形。全量报告，不预设方向或显著性门槛。
