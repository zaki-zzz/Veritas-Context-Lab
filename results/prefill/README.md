# Does the last input token change the result when processed separately?

[Paired observations](pairs.json) · [Counts](summary.json) · [Protocol](protocol.json) · [Prior output-budget comparison](../budget/README.md)

We held all 246 input tokens fixed and varied how a model processed them before generating a response. The full pass fed 246 tokens at once. The split pass fed 245 and then the final token using the saved state. Neither pass generated an answer until all 246 tokens had been consumed. Each response had a fresh cache and the same 32-token cap.

|Width|Pairs|Full exact|Split exact|Both|Full only|Split only|Neither|First ID equal|All IDs equal|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|8|40|6|8|5|1|3|31|37|14|
|10|40|14|16|13|1|3|23|29|13|
|12|40|9|12|8|1|4|27|34|16|
|Total|120|29|36|26|3|10|81|100|43|

Width counts tokens in the standalone answer. Each width reuses 20 targets with two positions per target. These 240 completions add no new prompts. The pairs overlap with both the width and generation-budget studies. Do not combine them as independent samples.

## Control and stop events

For the full pass, 120/120 token sequences reproduced the earlier 32-token run using a separately written forward loop. Scores agreed in 120/120 cases. Stop events and output length agreed in 120/120.

|Schedule|Line feed|End ID|Cap reached|
|---|---:|---:|---:|
|246|89|6|25|
|245 + 1|95|6|19|

We stop at the first line feed, end ID 151643 or 151645, or cap. A line feed or end ID can coincide with the cap. Exact means the visible first line, stripped of surrounding whitespace, equals the case-sensitive target. The end ID is excluded. A separate local pass decoded all generated IDs through the GGUF tokenizer and checked the texts, scores and stops.

## Scope and methods

The difference between the previous llama.cpp and ONNX results motivated this follow-up. We specified the comparison locally before running it. It was not externally preregistered. We sorted input digests, shuffled with seed 262512, and alternated the first schedule across prompts. Both schedules used the same ONNX model artifact, CPU execution provider, five intra-op threads, one inter-op thread and greedy decoding. We checked the lengths of all 48 key/value cache tensors at every step. Masks cover the entire prefix and position IDs are absolute.

The experiment measures sensitivity to a single split point in one configuration. It cannot tell which numerical operation matters or isolate the cause of a gap between different model artifacts and runtimes. All observations concern generated sequences. They do not directly measure attention or retention. AI assisted with design, implementation, execution, analysis and writing.

## Offline audit

Run from the repository root using Python 3.10+ with the standard library.

~~~sh
python -m veritas.prefill_audit
python -m unittest tests.test_prefill
python verify_results.py
~~~

The public audit joins all input digests to the earlier studies and checks event combinations, prefix bounds and paired counts. The common prefix describes full versus split outputs. The control prefix compares the full output to the earlier 32-token decode. Prefix lengths count generated token IDs, including stop IDs. A public observer cannot independently re-score the private generated text.

## Repeat the experiment

Use Python 3.13 with [the same model and package versions](../budget/README.md#repeat-inference). The raw comparison needs the earlier budget run in BASELINE. Use empty directories outside the repository for raw data and a new path for EXPORT. A STOP file in RAW pauses after a case. Remove the file and repeat the command to resume.

~~~sh
python -m veritas.budget --model MODEL --out BASELINE
python -m veritas.prefill --model MODEL --out RAW
python -m veritas.prefill_audit --model MODEL --raw RAW --baseline BASELINE --export EXPORT
~~~

The raw audit requires the baseline to reproduce the published budget observations. It rebuilds the token arrays, re-decodes each prefix, checks the cache-length trace and computes both prefix lengths from the generated IDs. Floating-point behavior may differ on other machines. If the baseline changes, keep the new result separate from this comparison.
