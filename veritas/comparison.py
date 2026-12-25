"""Paired regression checks with explicit coverage and timing tolerances."""

from statistics import median

from .records import SCORED, require


def summary(rows):
    hits = sum(r["outcome"] == "hit" for r in rows)
    scored = sum(r["outcome"] in SCORED for r in rows)
    result = {"total": len(rows), "scored": scored, "hits": hits,
              "accuracy": hits / scored if scored else None}
    for metric in ("ttft_ms", "tokens_per_s"):
        values = [r[metric] for r in rows if r["outcome"] in SCORED and r[metric] is not None]
        result[metric] = median(values) if values else None
        result[metric + "_n"] = len(values)
    return result


def pair(before, after, tolerance):
    flags = []
    issues = []
    delta = {}
    if before is None:
        issues.append("new case")
    elif after is None:
        issues.append("missing case")
    elif "error" in (before["outcome"], after["outcome"]):
        issues.append("request error")
    elif any(before[k] != after[k] for k in ("prompt_sha256", "expected", "max_output")):
        issues.append("different prompt or output budget")
    else:
        old = before["outcome"]
        new = after["outcome"]
        if old in SCORED and new not in SCORED:
            flags.append("lost scored input")
        if old == "hit" and new == "miss":
            flags.append("retrieval regression")
        if old in SCORED and new in SCORED:
            for field, sign in (("ttft_ms", 1), ("tokens_per_s", -1)):
                a, b = before[field], after[field]
                if a is None or b is None or a == 0:
                    if a is not None and b is None:
                        issues.append(f"lost {field}")
                    continue
                change = 100 * (b - a) / a
                delta[field] = change
                if sign * change > tolerance:
                    flags.append("slower first token" if sign == 1 else "lower throughput")
    return {"before": before["outcome"] if before else None,
            "after": after["outcome"] if after else None,
            "change_pct": delta, "regressions": flags, "issues": issues}


def compare(baseline, candidate, tolerance):
    left = next(iter(baseline.values()))
    right = next(iter(candidate.values()))
    require(left["source"] == right["source"], "cannot compare synthetic and server data")
    cases = {key: pair(baseline.get(key), candidate.get(key), tolerance)
             for key in dict.fromkeys([*baseline, *candidate])}
    incomplete = any(item["issues"] for item in cases.values())
    regressions = sum(bool(item["regressions"]) for item in cases.values())
    scored_pairs = sum(item["before"] in SCORED and item["after"] in SCORED
                       and not item["issues"] for item in cases.values())
    if not scored_pairs and not regressions:
        incomplete = True
    status = "incomplete" if incomplete else "regression" if regressions else "pass"
    return {
        "source": left["source"], "baseline": left["label"], "candidate": right["label"],
        "status": status, "tolerance_pct": tolerance, "regressed_cases": regressions,
        "scored_pairs": scored_pairs,
        "baseline_summary": summary(list(baseline.values())),
        "candidate_summary": summary(list(candidate.values())), "cases": cases,
    }
