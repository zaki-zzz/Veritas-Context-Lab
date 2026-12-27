"""Verify frozen input IDs or regenerate them locally from a pinned MMLU-Pro file."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "evidence" / "mmlu-pro.tsv"
SOURCE = "0e24a191921c2f453518a537a8b2117bd137e7714d4ef1565e9ba06c1ecb9ad8"
SEED = "veritas-mmlu-pro-10-v1/"
HEADER = "split\tquestion_id\tcategory\tprompt_sha256\titem_sha256"
COUNTS = {"calibration": 200, "evaluation": 1000}


def digest(text):
    return sha256(text.encode("utf-8")).hexdigest()


def normalize(text):
    """Collapse ASCII whitespace only. Preserve case, notation and punctuation."""
    return re.sub(r"[ \t\r\n\f\v]+", " ", text).strip(" ")


def select(records):
    # SQL orders by question_id. The first eligible copy wins independently
    # of category, correct option, model outputs and tokenization.
    seen = {}
    ids = set()
    for qid, prompt, choices, key, letter, category in records:
        if type(qid) is not int or qid < 0 or qid in ids:
            raise ValueError("invalid source id")
        ids.add(qid)
        if (not prompt or not normalize(prompt) or not choices or len(choices) != 10
                or not all(isinstance(s, str) and normalize(s) for s in choices)
                or len(set(map(normalize, choices))) != 10 or type(key) is not int
                or not 0 <= key < 10 or letter != "ABCDEFGHIJ"[key]):
            continue
        ph = digest(normalize(prompt))
        ih = digest(json.dumps([qid,prompt,choices], ensure_ascii=False, separators=(",",":")))
        item = (qid, category, ph, ih)
        if ph not in seen or qid < seen[ph][0]:
            seen[ph] = item
    return sorted(seen.values(), key=lambda item: (digest(SEED+str(item[0])), item[0]))


def render(items):
    if len(items) < sum(COUNTS.values()):
        raise ValueError("insufficient eligible items")
    lines = [HEADER]
    rows = iter(items)
    for split, count in COUNTS.items():
        for _ in range(count):
            lines.append("\t".join([split, *map(str, next(rows))]))
    return "\n".join(lines) + "\n"


def verify(text):
    head, *rows = text.splitlines()
    expected = [s for s,n in COUNTS.items() for _ in range(n)]
    if head != HEADER or len(rows) != len(expected):
        raise ValueError("wrong schema or cohort size")
    ids, prompts, items = set(), set(), set()
    categories = Counter()
    ranks = []
    for line, split in zip(rows, expected):
        label, qid, category, prompt, item = line.split("\t")
        if (label != split or not re.fullmatch("0|[1-9][0-9]*", qid)
                or not re.fullmatch("[a-z]+(?: [a-z]+)*", category)
                or not all(re.fullmatch("[0-9a-f]{64}", x) for x in (prompt,item))):
            raise ValueError("invalid manifest row")
        if qid in ids or prompt in prompts or item in items:
            raise ValueError("duplicate id, prompt or item")
        ids.add(qid)
        prompts.add(prompt)
        items.add(item)
        ranks.append((digest(SEED+qid), int(qid)))
        if split == "evaluation":
            categories[category] += 1
    if ranks != sorted(ranks):
        raise ValueError("selection rank order changed")
    return dict(counts=COUNTS, evaluation_categories=dict(categories))


def rebuild(path):
    if sha256(path.read_bytes()).hexdigest() != SOURCE:
        raise ValueError("unexpected parquet digest")
    import duckdb  # Optional and only needed when reconstructing the cohort.
    with duckdb.connect() as db:
        rows = db.execute("SELECT question_id, question, options, answer_index, answer, category "
                          "FROM read_parquet(?) ORDER BY question_id", [str(path)]).fetchall()
    selected = select(rows)
    return render(selected), len(selected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="pinned local Parquet file for full regeneration")
    args = parser.parse_args()
    text = MANIFEST.read_text(encoding="utf-8")
    report = verify(text)
    if args.source:
        rebuilt, count = rebuild(args.source)
        if rebuilt != text:
            raise ValueError("reconstructed cohort differs")
        report["eligible_distinct"] = count
    report["manifest_sha256_lf"] = digest(text)
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
