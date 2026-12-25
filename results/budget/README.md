# Two generation budgets on the same 120 inputs

[Counts](summary.json) · [Pairs](pairs.json) · [Run specification](protocol.json) · [Original 246-token inputs](../width/README.md)

## What changed?

We repeated the 120 prompts of the width study in ONNX Runtime. Instead of setting slot sizes, we imposed generation budgets of 10 and 32 tokens in a local greedy decoder. Every input was rebuilt from the same 20 seeds and matched to the earlier token-array digest before generation. Each case runs from a fresh key/value cache. This adds 240 completions on existing inputs. These are paired repeated measures, with 60 underlying targets and two positions each.

|Standalone target width|Pairs|Exact at 10|Exact at 32|Both|Only 10|Only 32|Neither|
|---|---:|---:|---:|---:|---:|---:|---:|
|8|40|6|6|6|0|0|34|
|10|40|1|14|0|1|14|25|
|12|40|0|9|0|0|9|31|
|Total|120|7|29|6|1|23|90|

Among 7 exact answers at the ten-token cap, 1 ended early, 5 hit the cap with a newline and 1 hit it without a newline. 120 of 120 pairs matched through the shorter output. The full raw audit decoded every trajectory and checked each stop against its preceding prefixes. A second local check using the original llama.cpp tokenizer independently verified visible text and scores for all 240 outputs.

### Agreement with the earlier llama.cpp run

|Available tokens|Both correct|Only llama.cpp|Only ONNX|Neither|
|---|---:|---:|---:|---:|
|10|7|36|0|77|
|32|29|78|0|13|


## Exploratory formatting check

After the primary analysis, we counted answers starting with the correct 12 characters after trimming whitespace. This looser rule counted 12 short answers and 38 long ones, including five and nine strict misses respectively. The one prompt correct only at ten tokens illustrates why the scoring rule matters. At 32 tokens the same code was followed by an explanation. Only the strict comparison was planned. This sensitivity check does not establish why the two configurations have different accuracy.

## Stop events

The decoder stops at the first generated token whose decoded prefix contains a newline, on end ID 151645 or 151643, or when the budget is reached. The exported flags can overlap. The visible answer excludes end IDs and text starting at the first newline. An exact answer equals the target after trimming outer whitespace. The budget indicator is computed by the experiment driver. It is not a server truncation flag.

## Interpretation

Within ONNX Runtime the only treatment is the output cap. Across configurations, engine, model artifact, quantization and stop implementation differ. The original 256-slot arm had ten tokens of nominal headroom, while the 512-slot arm had the full requested budget of 32. Cross-configuration outcomes only describe agreement on these prompts. Generation time and internal attention are outside the comparison.

Before ONNX inference we wrote a local plan fixing the input set, stop events and counts. It was not externally preregistered. We shuffled the list ordered by seed, standalone target width and position, using seed 265112, alternating which budget ran first. Each request used the CPU provider, five intra-op and one inter-op threads. All data in the public export are derived fields. AI assisted with design, software, experiments, analysis and writing.

## Offline replay

Run from the project root with Python 3.10+ and the standard library. The check joins every pair to its width-study digest, verifies coverage and recomputes counts. It cannot independently decode generated tokens from a public record.

~~~sh
python -m veritas.budget_audit
python -m unittest tests.test_budget
python verify_results.py
~~~

## Repeat inference

Use Python 3.13 and a dedicated environment on Windows. Install the versions from [requirements-budget.txt](../../requirements-budget.txt). From [the pinned ONNX Community revision](https://huggingface.co/onnx-community/Qwen2.5-0.5B-Instruct/tree/22942cb7d7ba4cc81bb4673549ca4d4614469b5e) place config.json, tokenizer.json and onnx/model_quantized.onnx together directly under MODEL. Verify the three digests in protocol.json. The original model is [Qwen2.5-0.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct). Models and libraries are separate downloads subject to their respective licenses. No external inference service is used.

~~~sh
python -m pip install -r requirements-budget.txt
python -m veritas.budget --model MODEL
python -m veritas.budget --model MODEL --out RAW
python -m veritas.budget_audit --model MODEL --raw RAW --export EXPORT
~~~

Use a fresh RAW directory outside the repository. The first command after installation only verifies prompt reconstruction. A file named STOP under RAW halts collection between cases. Remove it and run the same command to resume. Completed cases are checked before reuse. EXPORT must not exist. Keep raw responses and token IDs local. Platform and numerical differences may change generated sequences.
