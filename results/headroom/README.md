# When a correct answer is flagged

[Explore 150 pairs](https://zaki-zzz.github.io/Veritas-Context-Lab/results/headroom/) · [Order](protocol.json) · [Paired observations](pairs.json) · [Summary](summary.json)

We varied available generation space while holding the token array fixed within each pair. The 512-token slot reported truncation on 100 of 150 requests. **19 of those 100 still returned the exact code.** For the same prompts at 1,024 tokens the flag never appeared. A test that treats every flag as a wrong answer would undercount correct responses here. Neither a flag nor a correct answer establishes whether the server retained every input token.

## Paired outcomes

|Exact match after trimming|1,024 correct|1,024 incorrect|
|---|---:|---:|
|512 correct|60|0|
|512 incorrect|58|32|

In all 150 pairs the shorter output token sequence matched the beginning of the longer one, including ties. At 512 the 100 flagged requests were precisely those where generation used all the available slots and the stop label was limit. All other requests in both arms ended on the stop string. A descriptive check after collection found that the flag occurred when the larger slot emitted at least as many tokens as the smaller gap. Eleven of the 100 were ties. These are observations for one build and task.

|Free tokens at 512|Input|Pairs|Flag at 512|Flag and exact at 512|Exact at 512|Exact at 1,024|
|---:|---:|---:|---:|---:|---:|---:|
|1|511|15|15|0|0|12|
|2|510|15|15|0|0|11|
|4|508|15|15|0|0|12|
|8|504|15|15|0|0|12|
|10|502|15|15|4|4|12|
|11|501|15|11|5|8|11|
|12|500|15|9|7|12|12|
|13|499|15|5|3|11|11|
|16|496|15|0|0|13|13|
|32|480|15|0|0|12|12|

Exact is measured on every response here. In the original benchmark, flagged cases stay outside the eligible retrieval denominator. The two measures answer different questions. This is a separate follow-up with 300 requests. Do not pool its rates with the earlier 360, 180 and 60 request studies or the pilot.

## Design and limits

Qwen2.5 0.5B Instruct Q4_K_M, llama.cpp b13710 CPU on Windows, five threads, a single slot, prompt cache disabled, greedy sampling, 32 output tokens requested and newline stop. Five seeds, three target positions and ten lengths. Seed order was shuffled and the first slot alternated by seed. The 30 requests within a block were shuffled. Each pair shares the same prompt digest and seed. Different rows of the table change the prompt itself. Reusing targets across positions and lengths introduces dependence. No minimum safe gap or general maximum context length follows.

Both prompt counters matched the submitted length and the cached count was zero for all 300 responses. Local checks matched the release flags and token counts in server logs and rescored answers against the seed-derived targets. Public data omit the token IDs, text and logs. The common_prefix field is the number of matching leading generated token IDs. Offline verification checks internal consistency of exported fields. Independent rescoring requires running inference again. Software, experimental design and writing were AI-assisted.

## Reproduction

From the repository root, use Python 3.10+ for offline checks.

~~~sh
python -m veritas.headroom_audit
python verify_results.py
python -m unittest tests.test_headroom
~~~

To collect a new run use the pinned dependencies and model in [STUDY.md](../../STUDY.md). The follow-up used Python 3.13. Use empty directories outside your checkout for raw responses and exports. A STOP file in the raw folder halts after the current request. Rerun the collection command with the same files to resume after removing STOP. A crash that leaves extra unmatched log events needs manual inspection.

~~~sh
python -m veritas.headroom --server PATH_TO_LLAMA_SERVER --q4 PATH_TO_Q4 --out RAW
python -m veritas.headroom_audit --raw RAW --export EXPORT
~~~
