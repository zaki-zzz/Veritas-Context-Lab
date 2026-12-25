# When an exact context budget is rejected

Local pilot · one trial per grid point · exploratory, AI-assisted

Two quantizations of [Qwen2.5 0.5B Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF) ran sequentially with llama.cpp b13710, a single slot of 4,096 tokens, five CPU threads and a 32-token output budget on Windows. Each prompt contained a synthetic access code at position 0, 50 or 100 percent of the available filler. Seed 42. See [the paired report](comparison.html).

| Input | Q4_K_M | Q8_0 |
|---:|---|---|
| 512 | 3 hits | 3 hits |
| 2,048 | 3 hits | 3 hits |
| 4,032 | 3 hits | untested |
| 4,095 | 3 flagged truncations, full reported input counts | untested |
| 4,096 | 3 HTTP 400 rejections | untested |
| 8,192 | 3 HTTP 400 rejections | untested |

The six HTTP failures are separate from the 15 scored requests. [Boundary records](boundary.jsonl) record the status. [Server diagnostics](rejections.txt) identify context limits. The service refused prompts even when their input count equaled the configured context. No evidence here demonstrates silent truncation. The grid leaves 4,033 through 4,094 untested. Identical hit rates cannot establish accuracy equivalence. Timing differences are confounded by workload and order. No memory or GPU performance inference.

[Related work](https://github.com/NVIDIA/RULER) covers diverse context tasks. This pilot deliberately separates transport evidence from a single exact retrieval task. [llama-bench](https://github.com/ggml-org/llama.cpp/tree/master/tools/llama-bench) is complementary for throughput.

## One token below the context limit

At 4,095 input tokens, the server reported 4,095 evaluated tokens, one output token, an output limit and a truncation flag on all three requests. These observations are compatible with output exhaustion. They do not establish that any part of the input was discarded. See [the reviewed report](edge-reviewed.html) and [unaltered records](edge.jsonl). In particular, the raw one-token decode figure of one million tokens per second is an artifact of a sub-millisecond timer. There is no inter-token interval in a one-token answer. The current client suppresses this figure and the renderer omits it from older data.

## Reproduction

Use Python 3.12. The pilot launcher starts a private loopback server and stops that child when finished. Use fresh output prefixes. Server and weights are external.

```
python local_test.py PATH_TO_SERVER PATH_TO_Q4 run4 Q4_K_M
python local_test.py PATH_TO_SERVER PATH_TO_Q8 run8 Q8_0
python local_test.py PATH_TO_SERVER PATH_TO_Q4 limits Q4_K_M 4032,4096,8192
python local_test.py PATH_TO_SERVER PATH_TO_Q4 edge_trial Q4_K_M 4095
python -m veritas report run8.jsonl --baseline run4.jsonl -o paired.html
```

Model SHA-256 values

- Q4_K_M 74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db
- Q8_0 ca59ca7f13d0e15a8cfa77bd17e65d24f6844b554a7b6c12e07a5f89ff76844e

