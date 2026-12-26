# Veritas Context Lab

[简体中文](README.zh-CN.md)

[**Swap partners. Who wins?**](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/pairs/?en&row=5) Ten answers, five calls. Just changing which words shared a call changed the winner on **21/80 Qwen INT8** and **10/80 SmolLM2 INT8** questions on Windows. On question 5, try the second host and the experimental row-local decoder. [Test your own scorer](results/replay/pairs/TOOLS.md) · [Data and controls](results/replay/pairs/README.md)

[**What can one newline change?**](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/words/?en&model=smol&row=6) Holding word scores fixed, rescoring the final newline from a saved cache changed the winner on 31/80 Qwen INT8, 20/80 SmolLM2 INT8 and 0/80 Qwen FP32 questions. [Scores and controls](results/replay/words/README.md).

[**Can the same eleven tokens cancel?**](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/cancel/?en&row=1&pair=46) On fixed outputs, dropping the shared scores changed the top digit on 4/68 Qwen and 1/68 SmolLM2 prompts. In the first Qwen example, 4 gives way to 6. [Data and controls](results/replay/cancel/README.md).

[**Can a boundary matter nine digits later?**](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/equal/?en&mask=4) On Qwen, moving one token boundary changed schedule agreement at 28 of 612 later positions with the same text, token count and targets. Toggle AA in the [cache experiment](results/replay/equal/README.md) to see how one prediction changes.

[**A nearly unchanged mean hides 26 flips**](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/segment/?en&set=fresh&row=30&after=3) On a fresh grid the Qwen contrast fell from +2.551 to −0.011 percentage points. Of 492 matched positions, 14 gained a disagreement and 12 lost one. [Raw data and methods](results/replay/segment/README.md).

[**Does one space change the next choice?**](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/format/) Supplying a leading space raised disagreement between full and split prefill from 3.801% to 4.751% on Qwen. On SmolLM2 the entire change came from [prompt 90](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/format/?row=90). [960 conditional paths and the analysis](results/replay/format/README.md).

[**Can one token restore an answer?**](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/) After swapping the first differing token, Qwen followed the rest of the reference exactly in **55/130** directions and SmolLM2 in **63/86**. These counts require a further prediction. [Explore all 292 directions and the 76 immediate stops](results/replay/README.md).

[**How long does agreement last?**](results/replay/HORIZON.md) On the same 29 Qwen prompts, both directions matched the next token on 22 prompts. Only 11 matched through eight tokens.

[**Two wrong answers, one useful space**](results/replay/SPACE.md) In one SmolLM2 example, borrowing a single space recovered the code. Borrowing the next token too brought back the wrong answer. Four runs with identical 260 input IDs isolate a difference between prefill schedules.

[**Across two CPUs**](results/family/LINUX.md) The Windows and Ubuntu digests agree over all 2,738 generated IDs in 240 SmolLM2 outputs. [Compare your own run](veritas/host_tokens.py)

[**When did the outputs diverge?**](https://zaki-zzz.github.io/Veritas-Context-Lab/results/family/) [Method and data](results/family/README.md) On the same 120 texts, the two models flipped on just five texts in common. Every correct answer ended within 14 tokens. Only 11 of 18 Qwen flips and 12 of 24 SmolLM2 flips diverged before either answer stopped.

[**20 new seeds · test the 14-token rule**](https://zaki-zzz.github.io/Veritas-Context-Lab/results/holdout/) The 14-token check caught 18 of 18 changes in answer correctness on 120 fresh pairs. It triggered 68 more alerts on pairs whose scores agreed. [Protocol and data](results/holdout/README.md)

[**Can later tokens change an earlier prediction?**](results/scale/README.md) Replacing the final 16 tokens changed an earlier score vector on 120/120 inputs and the top choice on 3/120. Restricting the quantization statistics to the prefix brought both counts to zero.

[**When do two answers diverge?**](https://zaki-zzz.github.io/Veritas-Context-Lab/results/boundary/) A first-token check missed 12 of 13 changes in correctness. Drag the slider to see exactly when they surfaced. [Methods, data and controls](results/boundary/README.md)

**Same input, different answer?** Splitting the last token changed 77 of 120 generated sequences and flipped 13 exact-match outcomes. Three moved from correct to incorrect and ten moved the other way.

Related work measures [prefix reuse across weight formats](https://arxiv.org/abs/2609.04748) and [variation across inference configurations](https://arxiv.org/abs/2506.09501). Here each pair fixes the input IDs and isolates one split position in one ONNX configuration.

[Processing 246 tokens in one pass or two](results/prefill/README.md) compares generated sequences, stop events and exact answers on 120 existing prompts.

[ONNX Runtime replication · 240 completions](results/budget/README.md) on the same 120 token arrays. Compare independent output caps of 10 and 32 tokens and inspect stop events separately.

[Does a 12-character code fit in ten tokens?](https://zaki-zzz.github.io/Veritas-Context-Lab/results/width/) · [240 requests and replay](results/width/README.md)

With 246 input tokens, 30 of 107 flagged outputs still answered correctly. In 21 of those 30 the generated token sequence even included a newline. Explore 120 matched prompts at two slot sizes.

[300 paired requests](https://zaki-zzz.github.io/Veritas-Context-Lab/results/headroom/) · [Protocol and data](results/headroom/README.md)

In a follow-up at two slot sizes, 19 of 100 flagged responses returned the exact answer. All 150 pairs matched through the shorter output sequence. These counts describe one server build and task.

[60 fixed-input controls](https://zaki-zzz.github.io/Veritas-Context-Lab/results/matched/) · [Protocol and offline replay](results/matched/README.md)

[Interactive expanded study](https://zaki-zzz.github.io/Veritas-Context-Lab/results/) · [Results and release data](results/README.md)

[Open the 24-request pilot](https://zaki-zzz.github.io/Veritas-Context-Lab/) · [Run the benchmark](STUDY.md)

Veritas tests whether a model can retrieve one exact access code from a long archive. It places the same record at several positions, records the server's input evidence and streaming performance, and compares paired cases between runs.

[360-request protocol and 180-request replication](STUDY.md) · [Pilot findings](PILOT.md)

The core CLI uses Python 3.10 or newer with its standard library. Extract the ZIP and run the commands from the directory containing this README. There is no installation step.

## Try it offline

Open `fixtures/synthetic-report.html` directly, or regenerate the example with the following commands.

```sh
python3 -m veritas --help
python3 -m veritas fixture --variant baseline -o baseline.jsonl
python3 -m veritas fixture --variant candidate -o candidate.jsonl
python3 -m veritas report candidate.jsonl --baseline baseline.jsonl -o report.html
python3 -m veritas compare baseline.jsonl candidate.jsonl -o changes.json
```

**The example is entirely synthetic.** The fixture generator uses UTF-8 bytes as input tokens with a separate start marker. It simulates all answers, server observations, output counts and times. The two JSONL files under `fixtures/` contain the same data as the commands above. Each row, comparison and report identifies its source.

The last command deliberately exits **1**. In the candidate, two early cases slow down, two middle cases miss, and a late case reports truncation. Accuracy is 3 of 5 scored cases (60%). The sixth case appears separately in the evidence table.

Every command writes to stdout by default. `-o PATH` creates a new file and refuses an existing path. Use `python3 -m veritas COMMAND --help` for the available flags.

## Run against a local llama.cpp server

Only `run` sends model requests. It requires an already running llama.cpp server with the native `/tokenize` and streaming `/completion` routes. Supply the model, build and relevant context settings in the run label. For a full-input experiment, allow room in the server slot for the longest prompt plus the output budget.

```sh
python3 -m veritas run --url http://127.0.0.1:8080 --label "local build A" \
    --lengths 2048,8192,32768 --positions 0,10,50,90,100 \
    --trials 3 --seed 42 --max-output 32 --timeout 120 -o run-a.jsonl
python3 -m veritas report run-a.jsonl -o run-a.html
```

The default origin is `http://127.0.0.1:8080`. The client accepts plain HTTP on numeric loopback addresses (including `[::1]`) and maps `localhost` to `127.0.0.1`. It connects directly, ignores proxy variables and rejects redirects. Timeout is per socket operation in seconds. Each completion uses a fresh connection.

### How probes are built

- Each seed and one-based trial deterministically selects a target ID, a 12-character uppercase hexadecimal answer and decoy records. Lengths and positions share that trial's target and filler sequence. Changing grid order keeps each prompt reproducible with the same tokenizer.
- The client requests token IDs for the header, target record, question and fixed-size batches of filler. It enables `add_special` only for the header. It assembles IDs directly and submits a flat integer array. This defines the exact input even at boundaries where retokenizing joined text could change the count.
- Length includes the entire prompt, with at least 100 tokens reserved for filler. Position is the percentage of filler placed before the target, rounded to the nearest token with ties up. At 0% the target follows the header. At 100% it precedes the question. The cut may split a decoy record.
- The native raw completion uses temperature zero, the selected seed, `cache_prompt: false`, a newline stop string and the chosen output limit. It requests streamed token IDs. Prompt construction is deterministic. Output and timing can vary with server version, scheduling and hardware.
- Defaults are 1,024 and 4,096 input tokens, 10%, 50% and 90%, one trial, seed 42 and 32 output tokens. Positions are distinct integers in 0–100, lengths are distinct integers in 1–10,000,000, and seeds are in 0–2,147,483,647. Memory use grows with the largest prompt.

## Read the records

Each UTF-8 JSONL line is a schema 1 object, flushed as soon as its case finishes. The case ID is `seed/trial/length/position`. Records include `source`, `label`, the grid fields, `max_output`, SHA-256 of the compact JSON token array, zero-based `needle_start`, `needle_tokens`, expected and returned text, `exact`, observations, outcome and error. Unavailable observations are JSON null. A tokenization or request failure yields an error row and the run proceeds to the next case.

### Input evidence and scoring

The native terminal event supplies `truncated` and `tokens_evaluated` (recorded as `evaluated_tokens`). The separate `timings.prompt_n` value can reflect partial work due to caching and stays diagnostic. Veritas checks the following conditions in order.

| Outcome | Evidence |
| --- | --- |
| `error` | Construction, HTTP, decoding or stream failure, including a missing native stop event. |
| `truncated` | The server explicitly reports truncation, even if the answer matches. |
| `input_shortfall` | The reported count is below the submitted length. The cause is uncertain. |
| `unverified` | The count exceeds the submitted length, or both the count and an explicit negative truncation flag are absent. |
| `hit` | Full-input evidence and a case-sensitive exact answer after trimming surrounding whitespace. |
| `output_limit` | The answer differs and the server reports an output limit. |
| `miss` | Full-input evidence and a different answer without a reported output limit. |

Only hits and misses enter the retrieval denominator. A matching input count or explicit `truncated: false` with no conflicting count supports scoring. A wrong answer alone provides no truncation evidence. The server's metadata cannot establish which specific tokens survived a context shift. A miss can also reflect answer formatting or instruction following.

### Streaming measurements

- `ttft_ms` starts immediately before the completion HTTP request and ends on the first parsed event with a token ID or nonempty content, including whitespace. `ttft_basis` identifies the signal. Comments and empty events are ignored. With content-only servers, buffering can delay this observation. Tokenization and request serialization precede the timer.
- `elapsed_ms` ends at the native `stop: true` event. `tokens_per_s` divides server-reported output tokens by elapsed seconds, including prompt evaluation. The count comes from `tokens_predicted` or `timings.predicted_n`. SSE event counts never substitute for tokens.
- `decode_tokens_per_s` uses the server's `timings.predicted_n` divided by `timings.predicted_ms / 1000` when available. Missing counts, single-token decode intervals, missing first-token signals and zero time denominators leave the corresponding measurements null.

## Compare runs

Repeat the grid with a different run label and output file, then use the same baseline for the JSON and HTML views.

```sh
python3 -m veritas compare run-a.jsonl run-b.jsonl --tolerance-pct 15
python3 -m veritas report run-b.jsonl --baseline run-a.jsonl --tolerance-pct 15 -o comparison.html
```

Pairs require the same case ID, prompt digest, expected answer and output budget. Veritas rejects mixed synthetic and server data. A hit becoming a miss or a scored case losing eligibility is a regression. For scored pairs, a first-token increase or end-to-end throughput decrease strictly greater than the tolerance (default 20%) also triggers a regression. Deltas are signed percentages relative to the baseline. An unavailable or zero baseline value has no relative delta. Timing checks are per case and can reflect measurement noise. Run summaries show medians of available scored observations.

| Exit | Meaning |
| --- | --- |
| 0 | Successful generation or report rendering, or a comparison that passes. |
| 1 | Complete comparison with at least one regression. |
| 2 | Invalid input, I/O or request error, or incomplete comparison. |

An incomplete comparison lists added or missing cases, request errors, incompatible prompts or output budgets, and lost timing measurements. It takes precedence over regression status. No comparable scored pairs and no detected regression also gives an incomplete result. Report rendering preserves the comparison verdict inside the page.

The HTML file works offline using semantic headings, labelled keyboard-scrollable tables, captions, row and column headers, visible focus and text outcomes. It includes no scripts or remote resources.

## Offline tests

```sh
python3 -B -m unittest discover -v
```

The suite uses deterministic fixtures, a controlled clock, CLI subprocesses and a temporary loopback HTTP stub on an ephemeral port. It exercises chunked SSE, error recovery, prompt placement up to 65,536 synthetic tokens, scoring, comparisons, HTML structure and escaping. The suite requires permission to bind a loopback socket. For the separate live CPU pilot, see [PILOT.md](PILOT.md), [quantization comparison](comparison.html) and [boundary observations](boundary.html).
