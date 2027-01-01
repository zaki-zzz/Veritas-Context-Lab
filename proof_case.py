"""Independent exhaustive integer oracle over the original binary64 scores."""
import hashlib
import json
from veritas import agreement_view, budget_view, layout_agreement, pair_budget, paired_threshold
from veritas import adjacent_precision, job_overlap, split_replay, split_receipts, split_archive
from veritas.fallback_witnesses import check as fallback_check
from veritas.row_exchanges import replay as row_exchange_replay
from pathlib import Path
from fractions import Fraction
from itertools import combinations, permutations, product
from collections import Counter
from veritas.browser_replay import check as browser_check
from veritas.choice_coverage import replay as choice_coverage
from veritas.matching_guard import certify
from veritas.loss_frequency import calibration as calibration_frequency
from veritas.heldout import lock, LOCK, normalized
from veritas.calibration_report import audit_rotations
from veritas.scale_envelope import counterexample
from veritas.cohort import MANIFEST, verify
from veritas.llama_calibration import endpoint_check
from veritas.llama_replay import replay as replay_llama
from veritas.cpu_repeat import history as cpu_history
from veritas.cpu_evidence import replay as cpu_evidence
from veritas import orientation, margin_transfer
from veritas.calibration_audit import require, validate_one
from veritas.llama_replay import compare_rows
from veritas.pair_audit import read as read_row
from veritas.llama_integration import frozen_inputs as llama_boundaries, verify as check_llama
from veritas.solo_reachability import replay as solo_reachability
from veritas.primary_replay import replay as primary_replay
from veritas.smol_calibration import COMMITMENT, input_summary
from veritas.family_comparison import replay as compare_families


def matchings(vertices):
    if not vertices:
        yield ()
        return
    a, *rest = vertices
    for b in rest:
        for suffix in matchings([x for x in rest if x != b]):
            yield ((a, b),) + suffix


def oracle(ref, edges, schedules, candidate, *, trace=None, observe=None):
    """Scale binary64 inputs to an integer lattice before summing or subtracting."""
    d = max(v.as_integer_ratio()[1] for v in list(ref) + [x for e in edges for x in e[2:]])

    def units(x):
        num, den = x.as_integer_ratio()
        return num * (d // den)

    scores = {(i,j): (units(ref[i]) + units(x), units(ref[j]) + units(y))
              for i,j,x,y in edges}
    if set(scores) != set(combinations(range(len(ref)), 2)):
        raise ValueError("incomplete grid")

    if candidate is None:
        first = [value for i in range(0,len(ref),2) for value in scores[i,i+1]]
        candidate = first.index(max(first))

    def margin(schedule, collect=True):
        values = [None] * len(ref)
        for i, j in schedule:
            values[i], values[j] = scores[i, j]
        if any(x is None for x in values) or len(schedule)*2 != len(ref):
            raise ValueError("invalid witness")
        own = values.pop(candidate)
        gap = own - max(values)
        if collect and observe is not None:
            observe(schedule, gap)
        return gap

    low = min(map(margin, schedules))
    proof = certify(ref, edges, candidate)
    if trace is not None:
        trace.append(low < 0 and proof["gap"] >= 0)
    if margin(proof["matching"], collect=False) != low or proof["gap"] != Fraction(low, d):
        raise ValueError("guard or witness disagrees with enumeration")
    return (low > 0) - (low < 0)


def round_robin(wheel):
    sample = []
    for _ in range(9):
        pairs = [tuple(sorted((wheel[i], wheel[-1-i]))) for i in range(5)]
        sample.append(tuple(sorted(pairs)))
        wheel = [wheel[0], wheel[-1], *wheel[1:-1]]
    if len({e for m in sample for e in m}) != 45:
        raise ValueError("incomplete round robin")
    return tuple(sorted(sample))


def anchored_rotations():
    # Enumerate every labelling that puts the adjacent matching in round 1.
    # Collapse identical sets of nine schedules, ignoring their order.
    variants = set()
    for order in permutations(range(0,10,2)):
        for bits in product((0,1), repeat=5):
            left = [a+b for a,b in zip(order,bits)]
            right = [a+1-b for a,b in zip(order,bits)]
            variants.add(round_robin(left + right[::-1]))
    return variants


def controls():
    config = lock()
    results = {}
    processes = set()
    for name,tag in (("qwen","int8"),("fp","fp32")):
        path = Path(f"evidence/calibration-{tag}.jsonl")
        result = audit_rotations(path)
        with path.open("rb") as stream:
            processes.add(json.loads(stream.readline())["process"])
        reference = config["calibration"][name]
        if (result["export"] != name or result["cutoff_exact"] != reference["cutoff_exact"]
                or result["sha256"] != reference["sha256"]):
            raise ValueError("wrong calibration or threshold")
        results[name] = result
    if len(processes) != 2:
        raise ValueError("need distinct control processes")
    return results["qwen"], dict(fp32=results["fp"],lock=normalized(LOCK))


def partitions(nodes, b):
    if not nodes:
        yield ()
        return
    for other in combinations(nodes[1:], b-1):
        group = (nodes[0],) + other
        for tail in partitions([x for x in nodes if x not in group], b):
            yield (group,) + tail


def batches():
    from veritas.batch_guard import certify_batches, _representatives
    from math import comb
    import hashlib
    records = {}
    for k,b in ((10,2),(9,3),(12,4)):
        # Synthetic signed integers. No model or held-out observations.
        table = {c:tuple(x-128 for x in hashlib.sha256(bytes(c)).digest()[:b])
                 for c in combinations(range(k), b)}
        best = [None] * k
        def leads(schedule):
            values = [None] * k
            for block in schedule:
                for index,score in zip(block,table[block]):
                    if values[index] is not None:
                        raise ValueError("overlapping groups")
                    values[index] = score
            if None in values:
                raise ValueError("incomplete partition")
            return [x-max(values[:i]+values[i+1:]) for i,x in enumerate(values)]
        count = 0
        for schedule in partitions(list(range(k)), b):
            count += 1
            for i,x in enumerate(leads(schedule)):
                if best[i] is None or x < best[i]:
                    best[i] = x
        if count != {2:945,3:280,4:5775}[b]:
            raise ValueError("oracle coverage")
        sizes = []
        queries = 0
        for target in range(k):
            result = certify_batches(table, k, b, target)
            if (result["margin"] != best[target] or
                    leads(result["witness"])[target] != best[target]):
                raise ValueError("minimum or witness differs from full enumeration")
            keep = _representatives(table,target,b)
            sizes.append(len(keep))
            for group in table:
                if target not in group:
                    continue
                allowed = set(group).isdisjoint
                full = max(max(table[c]) for c in table if allowed(c))
                if full != max(max(table[c]) for c in keep if allowed(c)):
                    raise ValueError("incorrect maximum after compression")
                queries += 1
        records[str(b)] = dict(k=k, measured_groups=len(table), partitions=count,
                               external_rows=comb(k-1,b), max_retained=max(sizes),
                               queries_verified=queries, targets_verified=len(best))
    return records


def rational_batch(rows, layers, ids):
    """Subset-first oracle. Use Fraction and built-in ties-to-even rounding."""
    values = [[Fraction(x) for x in rows[i]] for i in ids]
    peaks = []
    for weights in layers:
        high = max(map(max, values))
        peaks.append(high)
        step = high / 255 if high else Fraction(1)
        rounded = [[step * round(x / step) for x in row] for row in values]
        values = [[max(Fraction(), sum(a*b for a, b in zip(row, w))) for w in weights]
                  for row in rounded]
    return tuple(peaks), dict(zip(ids, map(sum, values)))


def verify_traces(rows, layers, batch):
    from veritas.layer_traces import traces
    from hashlib import sha256
    table = {}
    expected = [{} for _ in rows]
    for ids in combinations(range(len(rows)), batch):
        key, scores = rational_batch(rows, layers, ids)
        table[ids] = key, scores
        for i, score in scores.items():
            previous = expected[i].setdefault(key, score)
            if score != previous:
                raise ValueError("more than one target score for a trace")
    frozen = []
    for i, wanted in enumerate(expected):
        got = traces(rows, layers, batch, i)
        if set(got) != set(wanted):
            raise ValueError("missing or spurious maximum sequence")
        for key in sorted(got):
            score, witness = got[key]
            if (witness not in table or i not in witness or score != wanted[key]
                    or table[witness][0] != key or table[witness][1][i] != score):
                raise ValueError("invalid target or batch witness")
            frozen.append([i, list(map(str, key)), str(score)])
    return dict(subsets=len(table), target_subsets=len(table)*batch,
                target_traces=len(frozen),
                variable_scores=sum(len(set(r.values())) > 1 for r in expected),
                score_sha256=sha256(json.dumps(frozen, separators=(",", ":")).encode()).hexdigest())


def layer_control():
    data = json.loads(Path("evidence/layer-inputs.json").read_bytes())
    return {str(batch): verify_traces(data["rows"], data["layers"], batch)
            for batch in data["batches"]}


def between_jobs(model, earlier, later):
    """Post hoc comparison of fixed-order winners on the same 200 inputs."""
    first, *old = earlier.read_bytes().splitlines()
    second, *new = later.read_bytes().splitlines()
    a, b = read_row(first), read_row(second)
    orientation.check_plan(b, model)
    require(a["process"] != b["process"], "need distinct calibration jobs")
    require(all(a[key] == b[key] for key in ("source", "split", "manifest", "env", "tokens")),
            "unaligned calibration jobs")
    require(len(old) == len(new) == 200, "incomplete calibration jobs")
    counts = Counter()
    for stamp, previous, measured in zip(b["tokens"], old, new, strict=True):
        baseline, block = read_row(previous), read_row(measured)
        validate_one(baseline, stamp, a["process"])
        orientation.check_row(block, stamp, b["process"])
        current = block["forward"]
        diff = compare_rows(baseline, current)
        require(not diff["old"]["top_ties"] and not diff["new"]["top_ties"],
                "between-job comparison needs unique winners")
        counts["prefix_changed"] += baseline["prefix"] != current["prefix"]
        counts["cache_changed"] += baseline["cache"] != current["cache"]
        counts["adjacent_changed"] += diff["old"]["winner"] != diff["new"]["winner"]
        counts["items_with_change"] += diff["changed_winners"] > 0
        counts["changed_matchings"] += diff["changed_winners"]
    return dict(counts, items=200, matchings=200 * 945)


def precision_jobs():
    record = read_row(Path("evidence/adjacent-run.json").read_bytes())
    require(record["head"] == "cd3668acf02b69839b1acdc039b3d88e10c37648" and
            record["run"] == "https://github.com/zaki-zzz/Veritas-Context-Lab/actions/runs/52124643079",
            "collection revision or job changed")
    seen, results, tables = set(), [], []
    previous = adjacent_precision.history()
    for lane, artifact in zip((1, 2), record["artifacts"], strict=True):
        raw = Path(f"evidence/adjacent-{lane}.json").read_bytes().replace(b"\r\n", b"\n")
        require(artifact["lane"] == lane and hashlib.sha256(raw).hexdigest() == artifact["sha256"],
                "unexpected adjacent archive")
        receipt = read_row(raw)
        require(receipt["lane"] == lane, "adjacent lane")
        results.append(adjacent_precision.verify(receipt, previous))
        tables.append([[adjacent_precision.endpoint(row) for row in run["records"]]
                       for run in receipt["runs"]])
        seen.update(run["plan"]["process"] for run in receipt["runs"])
    require(len(seen) == 8, "shared process across jobs")
    for a, b in zip(*tables, strict=True):
        require(a == b, "archived cross-job scores or digests differ")
    return results


def check_split_leaders(data):
    """Each of the 36 localized selections refers to three archived columns."""
    require(set(data) == {"270", "271", "272", "415", "416", "417"}, "split items")
    for columns in data.values():
        require(len(columns) == 3, "split columns")
        for entry in columns:
            for mode in ("p", "m", "s"):
                choice, _, _, scores = entry[mode]
                require(len(scores) == 10, "split scores")
                best = max(scores)
                leaders = [chr(65 + i) for i, score in enumerate(scores) if score == best]
                require(leaders == [choice], "split winner")


def replay():
    page = Path(__file__).with_name("split.html").read_text(encoding="utf8")
    line, = [s for s in page.splitlines() if s.startswith("const data=")]
    check_split_leaders(json.loads(line[len("const data="):-1]))
    schedules = list(matchings(range(10)))
    if len(set(schedules)) != 945:
        raise ValueError("enumeration")
    models = {}
    guard_misses = []
    losses = {m: set() for m in schedules}
    for name in ("qwen", "smol", "fp"):
        path = Path("results/replay/pairs") / (name + ".jsonl")
        counts = {"positive": 0, "zero": 0, "negative": 0}
        counts["independent_range_abstentions"] = 0
        counts["saved_fallback_ids"] = []
        counts["sample_misses"] = []
        sample = round_robin(list(range(10)))
        for n, line in enumerate(path.read_bytes().splitlines(), 1):
            row = json.loads(line)
            if row["meta"]["index"] != n:
                raise ValueError("wrong item order")
            ref = row["reference"]
            edges = [e[:4] for e in row["pairs"]]
            # Independently select the smallest-index leader in the adjacent pairing.
            initial = {v: Fraction(ref[v])+Fraction(z) for i,j,x,y in edges
                       if i%2 == 0 and j == i+1 for v,z in ((i,x),(j,y))}
            target = max(range(10), key=initial.get)
            sign = oracle(ref, edges, schedules, target, trace=guard_misses)
            table = {(i,j): {i: Fraction(ref[i])+Fraction(x), j: Fraction(ref[j])+Fraction(y)}
                     for i,j,x,y in edges}
            own = min(t[target] for t in table.values() if target in t)
            other = max(z for t in table.values() for v,z in t.items() if v != target)
            if own <= other:
                counts["independent_range_abstentions"] += 1
                if sign > 0:
                    counts["saved_fallback_ids"].append(n)
            elif sign <= 0:
                raise ValueError("range bound violated")
            if sign < 0:
                def loses(m):
                    values = {v:z for e in m for v,z in table[e].items()}
                    return values[target] < max(values.values())
                for m in schedules:
                    if loses(m):
                        losses[m].add((name,n))
                if not any(map(loses, sample)):
                    counts["sample_misses"].append(n)
            counts[{1:"positive", 0:"zero", -1:"negative"}[sign]] += 1
        if sum(counts[x] for x in ("positive","zero","negative")) != 80:
            raise ValueError("item count")
        models[name] = counts
    total = sum(m["negative"] for m in models.values())
    hist = Counter(total - len(set().union(*(losses[m] for m in variant)))
                   for variant in anchored_rotations())
    # Both methods see the same 45 pairs. A miss means no sampled loss
    # for the adjacent-pair leader even though a strict losing schedule exists.
    int8, frozen = controls()
    families = compare_families()
    for metric, counts in families["paired"].items():
        if counts["both"] + counts["qwen_only"] != int8[metric]:
            raise ValueError("paired Qwen totals disagree with enumeration")
    return dict(precision_jobs=precision_jobs(),
                margin_transfer=margin_transfer.check(),
                transfer_item_76=margin_transfer.replay("qwen", 76)["wheel_minimum"],
                job_agreement={m: job_overlap.replay(m) for m in job_overlap.TAGS},
                adjacent_history=adjacent_precision.contrast(*adjacent_precision.history()),
                fallback_witnesses=fallback_check(),
                row_exchanges=row_exchange_replay(),
                input_commitment_only=verify(MANIFEST.read_text(encoding="utf-8")),
                calibration_int8=int8, evaluation_lock=frozen, primary=primary_replay(),
                solo_reachability=solo_reachability(),
                split_order=split_archive.compact(),
                pair_budget={m: pair_budget.summary(m) for m in ("qwen", "fp")},
                budget_view=budget_view.verify(),
                paired_threshold=paired_threshold.replay(),
                layout_agreement=layout_agreement.compact(),
                agreement_view=agreement_view.verify(),
                split_receipts=split_receipts.replay(),
                mixed_layouts={m: split_replay.report(m) for m in ("qwen", "fp")},
                baseline=sum(len(m["sample_misses"]) for m in models.values()),
                observed=sum(guard_misses), envelope=counterexample(),
                anchored_miss_histogram={str(k):v for k,v in hist.items()},
                per_model=models, measured_pairs_per_item=45,
                schedules_verified=len(schedules)*240, batches=batches(),
                layer_control=layer_control(), browser_projection=browser_check(),
                llama_projection=check_llama(json.loads(Path("evidence/llama-check.json").read_bytes())),
                llama_endpoints=endpoint_check(), llama_boundaries=llama_boundaries(),
                llama_calibration=replay_llama(), cpu_history=cpu_history(),
                cpu_evidence=cpu_evidence(), ordered_controls=orientation.controls(),
                ordered_measurements={m: orientation.verify(Path(f"evidence/ordered-{m}.jsonl"), m)
                                      for m in orientation.MODELS},
                between_jobs={m: between_jobs(m, Path(f"evidence/calibration-{tag}.jsonl"),
                                               Path(f"evidence/ordered-{m}.jsonl"))
                              for m, tag in (("qwen", "int8"), ("fp", "fp32"), ("smol", "smol"))},
                smol_inputs=input_summary(json.loads(COMMITMENT.read_bytes())),
                family_comparison=families, choice_coverage=choice_coverage(),
                frequency={t:calibration_frequency(Path(f"evidence/calibration-{t}.jsonl"))
                           for t in ("int8", "fp32")})


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True))
