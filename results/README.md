# At the edge of a context slot

[Interactive results](https://zaki-zzz.github.io/Veritas-Context-Lab/results/) · [Study protocol](../STUDY.md) · [Separate pilot](../PILOT.md)

A CPU-only probe of a single llama.cpp build. Each request asked for one exact code. Under this protocol, a flag and a matching input count can occur together. The observations do not prove silent input loss.

## Paired 0.5B study

Of 360 requests, 180 were eligible for retrieval scoring. These yielded 133 exact hits and 47 misses. 120 requests were refused. 60 returned a full reported input count, a truncation flag and an output limit. 0 were excluded for other reasons.

One token below the slot size, 60 of 60 requests showed that three-way combination with exactly one output token. At or above the slot size, 120 of 120 requests returned HTTP 400. In every complete block the counts of server-side context-limit messages matched the refusals by length and capacity. These diagnostics corroborate the refusal reason for this build. They do not establish what the model attended to.

| Model | Slot | Seed | Exact | Eligible | Output flag + limit | HTTP 400 |
|---|---:|---:|---:|---:|---:|---:|
| 0.5B-Q4_K_M | 4096 | 43 | 9 | 9 | 3 | 6 |
| 0.5B-Q4_K_M | 4096 | 79 | 9 | 9 | 3 | 6 |
| 0.5B-Q4_K_M | 4096 | 137 | 3 | 9 | 3 | 6 |
| 0.5B-Q4_K_M | 4096 | 223 | 3 | 9 | 3 | 6 |
| 0.5B-Q4_K_M | 4096 | 307 | 9 | 9 | 3 | 6 |
| 0.5B-Q4_K_M | 8192 | 43 | 9 | 9 | 3 | 6 |
| 0.5B-Q4_K_M | 8192 | 79 | 9 | 9 | 3 | 6 |
| 0.5B-Q4_K_M | 8192 | 137 | 2 | 9 | 3 | 6 |
| 0.5B-Q4_K_M | 8192 | 223 | 2 | 9 | 3 | 6 |
| 0.5B-Q4_K_M | 8192 | 307 | 9 | 9 | 3 | 6 |
| 0.5B-Q8_0 | 4096 | 43 | 9 | 9 | 3 | 6 |
| 0.5B-Q8_0 | 4096 | 79 | 9 | 9 | 3 | 6 |
| 0.5B-Q8_0 | 4096 | 137 | 5 | 9 | 3 | 6 |
| 0.5B-Q8_0 | 4096 | 223 | 4 | 9 | 3 | 6 |
| 0.5B-Q8_0 | 4096 | 307 | 9 | 9 | 3 | 6 |
| 0.5B-Q8_0 | 8192 | 43 | 9 | 9 | 3 | 6 |
| 0.5B-Q8_0 | 8192 | 79 | 9 | 9 | 3 | 6 |
| 0.5B-Q8_0 | 8192 | 137 | 4 | 9 | 3 | 6 |
| 0.5B-Q8_0 | 8192 | 223 | 3 | 9 | 3 | 6 |
| 0.5B-Q8_0 | 8192 | 307 | 8 | 9 | 3 | 6 |

Of 180 matched prompts, 90 were scored on both quantizations. Both retrieved the exact answer in 63. Q4 alone succeeded in 1, Q8 alone in 6, and neither in 20. The same prompts recur across positions and a small set of seeds. These discordant counts are descriptive.

[Record-level measurements](primary/observations.jsonl) · [Context diagnostics](primary/diagnostics.json) · [Static report](primary/report.html) · [Protocol](primary/protocol.json)

## Interpretation

The primary run alternates the leading quantization across pairs of blocks. A fresh server starts per block. The response count comes from the server and cannot establish attention or retention. Seeds and positions reuse prompts. This is one retrieval template on one host. Timings include variation from other machine activity, including local file-transfer experiments. Do not infer a throughput advantage, a model-wide accuracy ranking, or a general context size.

The CSVs summarize length and position. The JSONL export omits model text, personal data, logs, machine paths, dates and system-wide GPU readings. The optional larger model runs separately. Model weights are not included. Data collection, validation and writing were AI-assisted.

Run the standard-library verifier from the repository root with `python verify_results.py`. For a new run, use the study CLI and its audit exporter. The raw timer values will vary.
