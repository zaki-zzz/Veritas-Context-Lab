# Does a 12-character answer fit in ten tokens?

[Inspect every pair](https://zaki-zzz.github.io/Veritas-Context-Lab/results/width/) · [Protocol](protocol.json) · [120 pairs](pairs.json) · [Summary](summary.json)

Every input had 246 tokens. In the 256-token slot, 107 responses carried a truncation flag. **30 of these were correct.** For 21 of those 30 the returned token IDs also decoded to a trailing newline or two. Nine ended exactly at the last character. The visible response stream omitted stop strings.

|Standalone code tokens|Pairs|Flag at 256|Flag and exact|Exact at 256|Exact at 512|
|---:|---:|---:|---:|---:|---:|
|8|40|27|21|34|34|
|10|40|40|9|9|36|
|12|40|40|0|0|37|

The 107 correct responses in the larger slot and 107 flags in the smaller slot are different sets. Both slots produced the right answer in 43 pairs. Only the larger succeeded in 64. Neither succeeded in 13. The predicted tokens matched through the shorter sequence in all 120 pairs. In each pair the flag at 256 agreed with whether the 512-slot response used at least ten tokens, including 21 ties. This checks an observation from the earlier [gap sweep](../headroom/), using new seeds. No inference about attention or silent loss follows.

## An exploratory whitespace check

All 240 decoded outputs began with one space. Tokenizing the expected code with that space changed the accounting. In the ten-token group, only 10 of 40 targets including the space fit in ten tokens. Nine of those 10 were retrieved correctly in both slots. Among the other 30, 27 were retrieved correctly only with the larger slot. A larger available budget can help even when the standalone code nominally fits. This check was motivated by observed outputs. The prompt did not explicitly prescribe the space.

## Design

Qwen2.5 0.5B Instruct Q4_K_M, llama.cpp b13710, Windows CPU, five threads, single slot, no prompt caching, native completion, greedy, newline stop, maximum 32 generated tokens. For each seed from 1001 through 1020, take the first deterministic 12-character hexadecimal candidate at each standalone token width. Reuse each of the 60 targets at two insertion positions. The later position uses half the filler available to the widest target line, rounded up. The earlier uses none before the target. Insertion offsets stay fixed across widths within seed and position. The final filler length adjusts to keep the total constant. Across widths, code contents and filler differ, so these counts cannot isolate a causal width effect.

Shuffle the 20 seeds using 252612, then run four groups of five with alternating first slot. Shuffle 30 requests in each slot block. Only the two slot settings within each pair receive identical arrays. Repeated targets are dependent. Do not pool these 240 requests with the other studies.

Each row includes the candidate index, insertion offset, prompt digest, count of matching leading output token IDs, standalone width, width including one leading space, and server counters. The small_lf and large_lf fields count decoded trailing line feeds omitted from the visible response. Exact means the returned text equals the target after trimming outer whitespace. The score ignores a trailing stop string. Software, analysis, experimental design and writing were AI-assisted.

## Reproduce

From the repository root with Python 3.10+ check the exported fields and counts.

~~~sh
python -m veritas.width_audit
python -m unittest tests.test_width
python verify_results.py
~~~

To run inference use Python 3.13 with the pinned dependency and weights in [STUDY.md](../../STUDY.md). Use a new RAW folder outside the repository and a nonexistent EXPORT path. A STOP file in RAW stops collection between requests. Reuse the same command to resume after removing STOP. If an interruption left an unmatched server event, inspect it before accepting any data.

~~~sh
python -m veritas.width --server SERVER --q4 WEIGHTS --out RAW
python -m veritas.width_audit --raw RAW --server SERVER --q4 WEIGHTS --export EXPORT
~~~

The raw audit checks server logs and replays tokenization without generating more completions. It reconstructs every input, decodes the output IDs and checks the visible text and exact score. This audit targets the recorded server's response format. A different version may require a new interpretation. Public files omit request text, answers, token arrays and logs. The offline check alone cannot rescore the original responses.
