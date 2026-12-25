# One prompt under four serving conditions

[Explore the matched results](https://zaki-zzz.github.io/Veritas-Context-Lab/results/matched/) · [Observations](observations.json) · [Collection order and digests](protocol.json)

This follow-up replays 15 distinct 4,095-token inputs from the 0.5B Q4 primary study. Five seeds × three placements × two context slots × two requested generation limits give 60 new completions. The original 360-request grid and the separate 180-request replication keep their own denominators.

| Slot | Output cap | Requests | One token | Limit stop | Truncation flag | Exact |
|---:|---:|---:|---:|---:|---:|---:|
| 4,096 | 1 | 15 | 15 | 15 | 15 | 0 |
| 4,096 | 32 | 15 | 15 | 15 | 15 | 0 |
| 8,192 | 1 | 15 | 15 | 15 | 0 | 0 |
| 8,192 | 32 | 15 | 0 | 0 | 0 | 10 |

Every request reported 4,095 evaluated input tokens, 4,095 prompt tokens and zero cached tokens. All four conditions within each prompt agreed on the first emitted token ID. A one-token output cap produces a limit stop at either slot size. Only the smaller slot sets the flag here. A short response and a truncation flag alone do not establish which tokens were processed internally. See the [generation guard](https://github.com/ggml-org/llama.cpp/blob/b13710/tools/server/server-context.cpp#L2250-L2257) and [native stop mapping](https://github.com/ggml-org/llama.cpp/blob/b13710/tools/server/server-task.cpp#L238-L245).

## Replay

From the repository root using Python 3.10 or later, run the first two commands for an offline summary and consistency checks. The final command performs inference. Supply your own local llama-server executable and Qwen2.5-0.5B-Instruct Q4_K_M GGUF as described in the [main protocol](../../STUDY.md). It uses psutil. Choose a dedicated, empty output directory. Reusing it resumes an interrupted run with the same binary and weights. A STOP file halts after the current request.

~~~sh
python -m veritas.matched
python verify_results.py
python -m veritas.matched --server /path/to/llama-server --q4 /path/to/q4.gguf --out runs/control
~~~

The CPU study used llama.cpp b13710 on Windows, five threads, one slot, no prompt caching, greedy decoding, native streaming with returned token IDs and a newline stop. Seed order was shuffled. The slot tested first alternated by seed, and each group of six placement and budget combinations was shuffled. The first_group field is a within-prompt equality label assigned in first-observed order. Labels do not identify tokens across prompts. Original answers, token IDs and service logs stay local. Locally we rescored all responses and matched all 60 release log entries against the reported flags and lengths. The public verifier can check exported consistency, not rescore the withheld answers.

All values are descriptive. The same five seed-derived targets recur at different placements. The two slots differ substantially in headroom. This follow-up cannot locate the minimum sufficient gap or measure internal attention. Other processes ran on the host. We do not compare latency here.
