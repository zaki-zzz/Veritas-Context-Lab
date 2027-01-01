# Veritas Context Lab

**Can changing which answers share a batch change the winner?** Replay recorded LLM scores for the same input under different pairings.

**[Replay question 62](https://zaki-zzz.github.io/Veritas-Context-Lab/stability/?lang=en&item=62)** · [All experiments](https://zaki-zzz.github.io/Veritas-Context-Lab/results/) · [Offline guide](stability/README.md) · [简体中文](README.zh-CN.md)

**[Both jobs pick I. Can J still win?](https://zaki-zzz.github.io/Veritas-Context-Lab/transfer.html?lang=en&item=76)** On calibration item 76, try the smallest lead. [Why nine rounds miss all 15 defeats](TRANSFER.md).

**[Both accuracies stay fixed. Does the paired test?](https://zaki-zzz.github.io/Veritas-Context-Lab/threshold.html#en)** Change two pairs in one subject. [Count all 264,600 directed changes](PAIRED-THRESHOLD.md).

On Qwen INT8 calibration question 62, B keeps the lead in all nine fixed rounds. Those rounds cover every pair. Across all **945** ways to group the ten options into five pairs, B loses **135** times. Select a square to see which option wins.

[![Pairing 235 on question 62. C beats B outside the nine fixed rounds.](62-en.png)](https://zaki-zzz.github.io/Veritas-Context-Lab/stability/?lang=en&item=62)

The replay reuses 45 measured pairs. These counts describe one calibration item. They cannot estimate live traffic or model accuracy. [How the pairs are counted](FREQUENCY.md) · [1,000 held-out questions](PRIMARY.md)

[Replay the comparison](SPEC.md) · Python 3.10+ · `python reproduce.py` · [Matching results](MATCHING.md)

[How many pairs must change for B to lose?](PAIR-BUDGET.md) · [Try three, then four, on primary item 79](https://zaki-zzz.github.io/Veritas-Context-Lab/budget.html#en/79/qwen/3)

[All 945 pairings agree. Splitting DE changes the answer.](SPLITS.md) [Compare the archive with two CPU jobs](https://zaki-zzz.github.io/Veritas-Context-Lab/split.html#en) · [Repeated order check](SPLITS.md#within-job-check)

[Why the totals show only 160 of 2,144 layout disagreements](AGREEMENT.md) · [Try the interactive comparison](https://zaki-zzz.github.io/Veritas-Context-Lab/agreement.html#en)

[Latest Batch-Pairing Replay](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/pairs/?en&row=5) · [Full `llama.cpp` Study Protocol](STUDY.md)

<details>
<summary>More studies on pairing, row order and CPU repeats</summary>

[Do row swaps explain the losses?](ORDERED.md) On 200 calibration items per export, each of three CPU runs found 0 changed logit digests in 9,000 pairs. The synthetic controls show when row order can matter.

[All 945 schedules agree on each run. The two jobs still pick different answers.](CPU-REPEAT.md) Replay 40 tables from two prompts with `python -B -m veritas.cpu_evidence`.

[B keeps A as its partner and still loses](ROW-EXCHANGES.md) · On item 100 only two other pairs change. Run `python -m veritas.row_exchanges --item 100` to inspect both scores.

[Replay the 14 fallback disagreements](https://zaki-zzz.github.io/Veritas-Context-Lab/fallback.html?lang=en) · [Download the offline page](https://raw.githubusercontent.com/zaki-zzz/Veritas-Context-Lab/main/fallback.html). On item 473, B cannot take D and C as partners at the same time.

[1,000 held-out questions](PRIMARY.md) · Nine rounds missed 104 of 503 possible INT8 strict losses. The exact guard routed 14 fewer items than independent extrema.

[When 945 pairings agree but the one-row call differs](SOLO-REACHABILITY.md) · On item 468 every pairing chose B and one-row scoring chose C.

[200 real calibration items](CALIBRATION.md) · Check 945 schedules per question offline.

[Which switches change correctness?](CHOICE-COVERAGE.md) · 104 questions could switch winners. On 82 of them, every reachable winner was wrong.

[Only one missed question was shared](SMOL-CALIBRATION.md) · Nine rounds missed 27 strict losses on Qwen and 10 on Smol across the same 200 prompts.

[Llama 3.2 3B on 200 calibration questions](LLAMA-CALIBRATION.md) · 34 possible losses, seven missed. On two repeated questions all 945 pairings agree within each run, yet the winner changes across runs.

[How often does the leader lose? 27 missed questions account for 2.97% of losing combinations.](FREQUENCY.md)

[Do all pairs suffice? Try the six-candidate example and larger groups](BATCHES.md)

[Which layer maxima can one batch actually reach?](LAYER-TRACES.md)

</details>

## Key Empirical Findings (Click Any Study to Replay in Browser)

### 1. Batch Pairing, Scoring & Quantization Scale Sensitivity (INT8 vs. FP32)

| Study | Controlled Perturbation | Observed Effect on Fixed Prompts | Interactive Replay & Data |
|---|---|---|---|
| **Batch-partner pairing** (`v0.21`) | Same 10 candidate options across 5 calls; only change which options share a batch call | Flips the winning answer on **21 / 80 Qwen INT8** and **10 / 80 SmolLM2 INT8** questions on Windows (**0 / 80** on Qwen FP32); exposes Windows vs. Ubuntu & row-local decoder divergence on Q5 | [Interactive replay →](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/pairs/?en&row=5) · [Data](results/replay/pairs/README.md) · [Check your grid](results/replay/pairs/TOOLS.md) |
| **Cached trailing newline** (`v0.20`) | Hold candidate word logits fixed; rescore only the trailing `\n` from shared KV cache vs. full pass | Flips top choice on **31 / 80 Qwen INT8** and **20 / 80 SmolLM2 INT8** questions (**0 / 80** on Qwen FP32) | [Interactive replay →](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/words/?en&model=smol&row=6) · [Data](results/replay/words/README.md) |
| **Shared-token cancellation** (`v0.19`) | Drop identical 11-token prefix scores from fixed candidate trajectories | Flips the top digit on **4 / 68 Qwen** and **1 / 68 SmolLM2** prompts (e.g. `4 → 6`) | [Interactive replay →](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/cancel/?en&row=1&pair=46) · [Data](results/replay/cancel/README.md) |
| **Suffix quantization leakage** | Replace final 16 tokens and inspect *earlier* prefix score vectors | Alters earlier prefix scores on **120 / 120** inputs (3 / 120 top-choice flips); restricting quantization scale estimation to the prefix drops both to **0 / 120** | [Study & data →](results/scale/README.md) |

### 2. Chunked Prefill (`246` vs. `245 + 1` Tokens) & Tokenization Boundaries

| Study | Controlled Perturbation | Observed Effect on Fixed Prompts | Interactive Replay & Data |
|---|---|---|---|
| **Single-token prefill split** | Feed identical 246 input IDs in one pass vs. `245 + 1` cached prefill in one ONNX build | Changes **77 / 120** generated sequences and flips **13 / 120** exact-match outcomes (3 correct→wrong, 10 wrong→correct) | [Prefill study →](results/prefill/README.md) · [Divergence slider](https://zaki-zzz.github.io/Veritas-Context-Lab/results/boundary/) ([data](results/boundary/README.md)) |
| **Single token-boundary shift** (`v0.18`) | Move one token boundary while keeping text, token count, and targets equal | Changes schedule agreement at **28 / 612** downstream positions (9 digits later) | [Interactive replay →](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/equal/?en&mask=4) · [Data](results/replay/equal/README.md) |
| **Zero-mean hidden flips** | Re-evaluate tokenization contrast on a fresh 492-position grid | Mean contrast drops to `−0.011 pp`, hiding **26 individual flips** (14 gained, 12 lost) | [Interactive replay →](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/segment/?en&set=fresh&row=30&after=3) · [Data](results/replay/segment/README.md) |
| **Leading space & trajectory recovery** | Inject a leading space or swap the first diverging token | Leading space raises full-vs-split disagreement (`3.801% → 4.751%` on Qwen); swapping 1 diverging token restores the full reference in **55 / 130** Qwen & **63 / 86** SmolLM2 directions | [Leading space →](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/format/) ([data](results/replay/format/README.md)) · [Token swap →](https://zaki-zzz.github.io/Veritas-Context-Lab/results/replay/) ([data](results/replay/README.md), [HORIZON](results/replay/HORIZON.md), [SPACE](results/replay/SPACE.md)) |
| **Cross-CPU determinism & 14-token rule** | Compare Windows vs. Ubuntu CPU digests and 20 holdout seeds | All **2,738** SmolLM2 token IDs match byte-for-byte across Windows & Ubuntu; a 14-token prefix check catches **18 / 18** correctness flips on 120 holdout pairs (with 68 false-positive alerts) | [Cross-CPU](results/family/LINUX.md) (`veritas/host_tokens.py`) · [Model family](https://zaki-zzz.github.io/Veritas-Context-Lab/results/family/) ([data](results/family/README.md)) · [Holdout](https://zaki-zzz.github.io/Veritas-Context-Lab/results/holdout/) ([data](results/holdout/README.md)) |

### 3. Long-Context Exact-Code Retrieval & Slot Headroom (`llama.cpp` / ONNX)

- **Exact 12-hex-character archive retrieval**: Pre-tokenized flat integer arrays eliminate retokenization drift across needle positions (`0%–100%`) and context lengths: [24-request pilot](https://zaki-zzz.github.io/Veritas-Context-Lab/) ([PILOT.md](PILOT.md)) · [360-request study & 180-request replication](STUDY.md) · [All results index](https://zaki-zzz.github.io/Veritas-Context-Lab/results/) ([results/README.md](results/README.md)).
- **Output budget & slot headroom**: [10 vs. 32 token budgets (240 ONNX completions)](results/budget/README.md) · [12-char code in 10 tokens](https://zaki-zzz.github.io/Veritas-Context-Lab/results/width/) ([data](results/width/README.md)) · [300 paired headroom requests](https://zaki-zzz.github.io/Veritas-Context-Lab/results/headroom/) ([data](results/headroom/README.md)) · [60 fixed-input controls](https://zaki-zzz.github.io/Veritas-Context-Lab/results/matched/) ([data](results/matched/README.md)).

---

## 30-Second Offline Quickstart (Python Standard Library Only)

Requires Python 3.10+ with **zero external `pip` packages** for the core CLI and audit verifiers.

### 1. Generate and Compare Synthetic Reports Offline

Open `fixtures/synthetic-report.html` directly in a browser, or run the full pipeline locally (note: `compare` intentionally exits `1` on the synthetic candidate to flag regressions):

```sh
python3 -m veritas --help
python3 -m veritas fixture --variant baseline -o baseline.jsonl
python3 -m veritas fixture --variant candidate -o candidate.jsonl
python3 -m veritas report candidate.jsonl --baseline baseline.jsonl -o report.html
python3 -m veritas compare baseline.jsonl candidate.jsonl -o changes.json
```

### 2. Verify Published Study Digests & Run Unit Tests

```sh
python3 -m veritas.prefill_audit
python3 -B -m unittest discover -v
```

---

## Probe a Local `llama.cpp` Server

Only `veritas run` issues network requests, restricted strictly to numeric loopback HTTP (`127.0.0.1` / `[::1]`, ignoring proxy variables and rejecting redirects). Start a local `llama.cpp` server exposing `/tokenize` and `/completion`, then run:

```sh
python3 -m veritas run --url http://127.0.0.1:8080 --label "local build A" \
    --lengths 2048,8192,32768 --positions 0,10,50,90,100 \
    --trials 3 --seed 42 --max-output 32 --timeout 120 -o run-a.jsonl
python3 -m veritas report run-a.jsonl -o run-a.html
```

## Input Evidence & Outcome Taxonomy

Veritas never treats a wrong answer alone as proof of context truncation. Every completion is classified against explicit server-reported token counts (`evaluated_tokens` / `truncated`):

| Outcome | Evidence Requirement |
|---|---|
| `error` | Prompt construction, loopback HTTP, decoding, or stream failure (including missing terminal stop event) |
| `truncated` | Server explicitly reports context truncation, even if the guessed code matches |
| `input_shortfall` | Reported evaluated token count is lower than submitted token array length |
| `unverified` | Evaluated count exceeds submitted length, or both count and explicit `truncated: false` are absent |
| `hit` | Verified full-input evaluation + exact case-sensitive 12-hex-character match |
| `output_limit` | Full-input evidence + non-matching answer + server reports hitting `max_output` |
| `miss` | Full-input evidence + non-matching answer without hitting `max_output` |

**What counts as a flip?** The [1,000-item MMLU-Pro study](PRIMARY.md) scores a space-prefixed answer label followed by a newline. A loss occurs when another label strictly outscores the initial winner under a different pairing. [The scoring protocol](EVALUATION.md) defines the reference pairs and tie rule. Checking answer accuracy also requires the answer key.

The synthetic prefill experiments compare greedy outputs for fixed inputs on specific runtime builds. Those counts describe the tested configurations. Related work includes [arXiv:2609.04748](https://arxiv.org/abs/2609.04748) and [arXiv:2506.09501](https://arxiv.org/abs/2506.09501).
