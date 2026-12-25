# Context capacity and output exhaustion

This protocol specifies a local CPU experiment. The request counts below are targets. A completed export, accompanied by its protocol and checksums, records observations. No synthetic rows enter this experiment.

## Design

The test asks for one exact 12-character code from a generated archive. In each matched pair of blocks, the sender submits the same token sequence to both quantizations. The protocol distinguishes an explicit server rejection, a flagged output at a full reported input count, and an eligible but incorrect answer.

| Factor | Levels |
|---|---|
| Primary models | Qwen2.5 0.5B Instruct Q4_K_M, Q8_0 |
| Secondary model | Qwen2.5 1.5B Instruct Q4_K_M |
| Slot size C | 4,096 and 8,192 tokens |
| Input length | 512, 2,048, C−64, C−1, C and 2C |
| Insertion position | 0%, 50%, 100% of available filler |
| Prompt seed | 43, 79, 137, 223, 307 |
| Output | Up to 32 tokens, temperature 0, stop at newline |

The primary grid has 360 requests. The secondary grid adds 180. The slot size is an experimental setting. No model capacity claim follows from it.

A fixed random seed of 20261225 shuffles ten pairs of (prompt seed, slot size) and the 18 conditions inside each pair. Corresponding quantizations share the same within-block order, alternating the first quantization over pairs. The secondary grid reuses that order. A fresh single-slot server starts per block with prompt caching disabled in both the process and request. The CPU worker uses five threads and no GPU layers. Compilation flags, thermal state, OS disk cache, other workloads and block order can still affect timing.

## Run locally

Use Python 3.12, [llama.cpp b13710](https://github.com/ggml-org/llama.cpp/releases/tag/b13710), and GGUF files from the official [0.5B](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF) and [1.5B](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/tree/91cad51170dc346986eccefdc2dd33a9da36ead9) repositories. Model files, third-party runtimes and their licenses are separate. The runner checks the weight digests in `veritas/study.py` and records the actual server digest. Supply your own verified executable and weights.

```sh
python -m pip install -r requirements-study.txt
python -m veritas.study --server PATH_TO_LLAMA_SERVER --q4 PATH_TO_0.5B_Q4 --q8 PATH_TO_0.5B_Q8 --larger PATH_TO_1.5B_Q4 --out runs
python -m veritas.study_audit runs/primary
python -m veritas.study_audit runs/larger
```

Omit `--larger` to run only the primary grid. No service outside the local machine receives a request. The server binds to a free IPv4 loopback port. A process lock prevents two workers writing the same study root. Each inference uses a 240-second socket timeout. Non-400 failures receive one retry and then stop the study. Completion HTTP 400 is recorded as a rejection. Its cause needs corroboration from a server diagnostic.

Open `runs/primary/report.html` or `runs/larger/report.html` locally. Refresh to see checkpoints. Each folder includes progress.json, protocol.json, records.jsonl and groups.json. The mixed-model ledger is for the study auditor. Use the per-model and per-capacity JSONL snapshots with the existing CLI.

To pause, create a file called `PAUSE` in the active grid folder. The worker stops between requests. Remove the marker and repeat the same command to resume. A changed protocol requires a new output root. Each completed row is flushed and synced to disk. A torn final line is discarded on resume. Malformed complete rows and duplicate cases halt the run. A process restart can change the timing environment.

## Evidence and export

A raw outcome of truncated records a server flag. When the server reports all requested tokens evaluated and an output limit at the same time, the summary separately labels the observation `full_count_with_limit`. The HTML flag column includes these rows. In the CSV, `full_count_with_limit` and `truncated` are disjoint. Only hits and misses enter the score.

TTFT is the delay before the first streamed token or visible content. Unavailable observations remain blank. The hardware metric samples the server process resident set at request start and every 150 ms. It is a lower bound on peak RSS. If nvidia-smi is installed, the ledger additionally records a system-wide memory reading at block start, which includes unrelated processes. No per-model VRAM attribution is possible. This CPU study does not compare accelerator performance.

```sh
python -m veritas.study_audit runs/primary --export results/primary
python -m veritas.study_audit runs/larger --export results/larger
```

The auditor verifies model identities, grid order, row schema and paired prompt digests before producing a new folder. The export includes aggregate CSVs, measurements without raw outputs, an HTML report, run protocol, per-file checksums and matched primary pairs. It omits local paths, logs, timestamps and system-wide GPU readings. Review the staged export before publication. The run directory is ignored by Git.

Use seed-level outcomes as repeated conditions. The three positions reuse shared prompt material. Neither the 360 requests nor individual timing measurements are independent samples of all language models.
