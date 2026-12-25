"""Portable evidence report for the CPU study. No server needed."""
from collections import Counter, defaultdict
from html import escape
import statistics


def med(values):
    values = [v for v in values if v is not None]
    return f"{statistics.median(values):,.1f}" if values else "—"


def render(progress, rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["model"], row["capacity"], row["length"]].append(row)
    lines = []
    for (model, cap, length), group in sorted(groups.items()):
        score = Counter(r["outcome"] for r in group)
        observed_limit = sum(bool(r["truncated"] and r["output_limited"]
                                  and r["evaluated_tokens"] == length) for r in group)
        cells = [model, cap, length, len(group), score["hit"], score["miss"], score["error"],
                 score["truncated"], observed_limit, score["input_shortfall"],
                 score["output_limit"], score["unverified"],
                 med(r["ttft_ms"] for r in group), med(r["rss_mib"] for r in group)]
        lines.append("<tr>" + "".join("<td>" + escape(str(v)) + "</td>" for v in cells) + "</tr>")
    headers = ["Model", "Slot", "Input", "N", "Hit", "Miss", "HTTP 400", "Flagged",
               "↳ Full + limited", "Short", "Output limit", "Unverified", "TTFT ms", "RSS MiB"]
    return f"""<!doctype html><html lang=en><meta charset=utf-8>
<meta name=viewport content="width=device-width, initial-scale=1"><title>Veritas • context evidence</title>
<style>body{{margin:4vw;background:#eff3f3;color:#132f38;font:16px/1.55 system-ui}}
h1{{font-size:clamp(27px,4vw,48px);letter-spacing:-.04em}}small{{font-weight:700;color:#116e66}}
progress{{width:100%;accent-color:#117568}}div{{overflow:auto;border:1px solid #c6d7d8;border-radius:10px}}
table{{width:100%;border-collapse:collapse;font-size:14px;white-space:nowrap}}
td,th{{padding:10px;text-align:right}}td:first-child,th:first-child{{position:sticky;left:0;text-align:left}}
tr,td:first-child{{background:white}}tr:nth-child(even),tr:nth-child(even) td{{background:#e4eeee}}
th{{background:#14313b;color:#fff}}p{{max-width:82ch}}</style>
<small>VERITAS / QWEN2.5 · CPU · {escape(progress["status"]).upper()}</small>
<h1>{progress["completed"]} of {progress["total"]} requests recorded</h1>
<progress aria-label="Study progress" value="{progress["completed"]}" max="{progress["total"]}"></progress>
<p>{escape(progress["updated"])} · Refresh this local file for updates.</p>
<div><table aria-label="Request counts by slot and input"><thead><tr>
{''.join('<th scope=col>'+h+'</th>' for h in headers)}</tr></thead><tbody>{''.join(lines)}</tbody></table></div>
<h2>How to read the observations</h2>
<p>Only hits and misses enter the retrieval score. HTTP 400 means the server rejected the request.
Flagged is the server truncation signal. Full + limited is a subset of flagged requests with a full
reported input count and an output limit. It must not be counted twice. This signal alone does not
establish input loss. Short means a reported input shortfall without a truncation flag.</p>
<p>TTFT is the median first token delay among cases with timing evidence. RSS is the median of per-case
sampled peak server resident memory. Each completed cell contains three positions and five prompt seeds.
Intermediate observations may be unbalanced.</p></html>"""
