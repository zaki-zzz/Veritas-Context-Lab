"""Accessible, portable HTML. Every value from a record is escaped."""

from collections import Counter, defaultdict
from html import escape

from .comparison import summary


STYLES = """
* {box-sizing:border-box}
body {margin:0;background:#f5f7fa;color:#162d41;font:1rem/1.55 system-ui,sans-serif}
main {margin:auto;max-width:78rem;padding:clamp(1rem,4vw,3rem)}
h1,h2,p {margin:0 0 .6rem}
h1 {font-size:clamp(2rem,5vw,3.25rem);line-height:1.15;letter-spacing:-.04em}
h2 {font-size:1.4rem;margin-top:2.3rem}
header {border-top:.4rem solid #076458;padding-top:1.25rem;overflow-wrap:anywhere}
.brand {color:#076458;font-weight:bold;letter-spacing:.15em}
.warning {background:#fff0cc;color:#693600;padding:.75rem 1rem;border-left:.3rem solid}
.grid {display:grid;grid-template-columns:repeat(auto-fit,minmax(min(13rem,100%),1fr));
       gap:1rem;margin:1.75rem 0}
.grid div {padding:1rem;background:white;border-bottom:.2rem solid #076458}
dt {font-weight:600}
dd {font-size:1.65rem;font-weight:700;margin:.2rem 0;font-variant-numeric:tabular-nums}
dd small {display:block;font-size:.95rem;font-weight:400;color:#405367}
.region {overflow:auto;border:1px solid #adbdcb;background:white;margin:1rem 0}
:focus-visible {outline:3px solid #1059ae;outline-offset:3px}
table {border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
caption {padding:.7rem;text-align:left;font-weight:bold}
th,td {padding:.65rem .85rem;text-align:left;vertical-align:top;
       border-top:1px solid #ced8e0;white-space:nowrap}
thead {background:#e2eaf1}
tbody tr:nth-child(even) {background:#f5f8fb}
td.wrap {white-space:pre-wrap;overflow-wrap:anywhere;min-width:14rem;max-width:30rem}
.good {color:#08594e;font-weight:650}
.bad {color:#9c2921;font-weight:650}
.note {color:#405367;max-width:80ch}
@media print {body {background:white} main {padding:0} .region {overflow:visible}
 table {font-size:8pt;table-layout:fixed} th,td,td.wrap {white-space:normal;
 padding:3pt;overflow-wrap:anywhere;min-width:0} tr {break-inside:avoid}}
"""


def display(value):
    if value is None:
        return "Unavailable"
    if type(value) is float:
        return f"{value:,.2f}"
    return escape(str(value))


def table(identifier, caption, headings, rows, wrap=()):
    html = [f'<div class="region" role="region" aria-labelledby="{identifier}" tabindex="0">',
            "<table>", f'<caption id="{identifier}">{escape(caption)}</caption>',
            "<thead><tr>"]
    html.extend(f'<th scope="col">{escape(title)}</th>' for title in headings)
    html.append("</tr></thead><tbody>")
    for key, *cells in rows:
        html.append(f'<tr><th scope="row">{display(key)}</th>')
        for i, cell in enumerate(cells, 1):
            style = "wrap" if i in wrap else ""
            if cell in ("miss", "truncated", "error"):
                style += " bad"
            elif cell == "hit":
                style += " good"
            html.append(f'<td class="{style}">{display(cell)}</td>')
        html.append("</tr>")
    html.append("</tbody></table></div>")
    return "".join(html)


def overview(rows):
    stats = summary(rows)
    acc = "Unscored" if stats["accuracy"] is None else f'{stats["accuracy"]:.1%}'
    cards = [
        ("Retrieval accuracy", acc, f'{stats["hits"]} hits / {stats["scored"]} scored'),
        ("Scored cases", stats["scored"], f'of {stats["total"]} total'),
        ("Median first token", stats["ttft_ms"], f'ms · {stats["ttft_ms_n"]} scored cases'),
        ("Median throughput", stats["tokens_per_s"],
         f'tokens/s · {stats["tokens_per_s_n"]} scored cases'),
    ]
    return '<dl class="grid">' + "".join(
        f"<div><dt>{name}</dt><dd>{display(value)}<small>{detail}</small></dd></div>"
        for name, value, detail in cards) + "</dl>"


def changes(result):
    rows = []
    for key, item in result["cases"].items():
        delta = item["change_pct"]
        findings = item["issues"] + item["regressions"]
        rows.append((key, item["before"], item["after"], delta.get("ttft_ms"),
                     delta.get("tokens_per_s"), ", ".join(findings) or "None"))
    return (
        f'<h2>Comparison with {display(result["baseline"])}</h2>'
        f'<p><strong>{display(result["status"]).capitalize()}</strong> · '
        f'{result["scored_pairs"]} comparable scored pairs. '
        f'{result["regressed_cases"]} cases regressed. Timing tolerance '
        f'{display(result["tolerance_pct"])}%.</p>'
        '<p class="note">Changes are relative to baseline. Higher first-token latency '
        'and lower throughput are worse. Only scored pairs have timing deltas.</p>'
        + table("comparison", "Paired changes", ("Case", "Baseline", "Current",
                "First token Δ (%)", "Throughput Δ (%)", "Findings"), rows, (5,)))


def render(records, result=None):
    rows = sorted(records.values(), key=lambda r: (r["length"], r["position"],
                                                   r["seed"], r["trial"]))
    label = display(rows[0]["label"])
    synthetic = rows[0]["source"] == "synthetic"
    source = "SYNTHETIC" if synthetic else "llama.cpp"
    parts = [
        '<!doctype html><html lang="en"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        f"<title>Veritas · {source} · {label}</title><style>{STYLES}</style></head>",
        '<body><main><header><p class="brand">VERITAS</p>',
        f"<h1>Long-context retrieval</h1><p>{label} · {source}</p></header>",
    ]
    if synthetic:
        parts.append('<p class="warning"><strong>Synthetic fixture.</strong> '
                     'Byte-based prompts, simulated answers and simulated timings.</p>')
    parts.append(overview(rows))
    parts.append('<p class="note">Only hits and misses count toward accuracy. '
                 'Latency runs from the request to the first streamed token ID or nonempty content. '
                 'Throughput includes prompt processing and streaming.</p>')
    counts = Counter(r["outcome"] for r in rows)
    parts.append("<p>" + " · ".join(f"{escape(k)} {v}" for k, v in sorted(counts.items()))
                 + "</p>")
    groups = defaultdict(list)
    for r in rows:
        groups[r["length"], r["position"]].append(r)
    cells = []
    for (length, position), group in groups.items():
        stats = summary(group)
        cells.append((f"{length:,} / {position}%", stats["hits"],
                      stats["scored"] - stats["hits"], len(group) - stats["scored"],
                      stats["ttft_ms"], stats["tokens_per_s"]))
    parts.extend([
        "<h2>Retrieval by position</h2>",
        '<p class="note">Position is the percentage of filler tokens before the target. '
        'The offset below counts tokens from the start of the full prompt, starting at zero.</p>',
        table("groups", "Scores and medians by input size and insertion point",
              ("Tokens / position", "Hits", "Misses", "Excluded", "First token (ms)",
               "Throughput (tokens/s)"), cells),
        '<p class="note">Case IDs list seed / trial / input tokens / position (%). '
        'Unavailable indicates missing data or an inapplicable measurement.</p>',
    ])
    if result:
        parts.append(changes(result))
    parts.extend([
        "<h2>Case evidence</h2>",
        '<p class="note">Truncated is a server flag. It can coexist with a complete prompt count and exhausted output space. It does not locate missing input. Decode speed is hidden for fewer than two output tokens. A smaller reported '
        'input count is an input_shortfall. Missing or conflicting evidence can leave '
        'input unverified. An incorrect answer at the output limit is excluded.</p>',
        table("evidence", "Server observations and timings",
              ("Case", "Offset", "Evaluated", "Truncated", "Outcome", "First token (ms)",
               "Elapsed (ms)", "Output tokens", "Tokens/s", "Decode tokens/s"),
              ((r["case"], r["needle_start"], r["evaluated_tokens"], r["truncated"],
                r["outcome"], r["ttft_ms"], r["elapsed_ms"], r["output_tokens"],
                r["tokens_per_s"], r["decode_tokens_per_s"] if (r["output_tokens"] or 0)>1 else None) for r in rows)),
        table("answers", "Exact answers after trimming outer whitespace",
              ("Case", "Expected", "Exact match", "Response or error"),
              ((r["case"], r["expected"], r["exact"], r["error"] or r["answer"] or "(empty)")
               for r in rows), (3,)),
        "</main></body></html>",
    ])
    return "\n".join(parts)

