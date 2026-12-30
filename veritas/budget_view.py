"""Verify the single-file pairing budget explorer against both frozen archives."""
import json
from hashlib import sha256
from pathlib import Path

from .agreement_view import resource
from .calibration_audit import require
from .pair_audit import read
from .row_exchanges import _table
from .solo_reachability import archive

PAGE = Path(__file__).resolve().parents[1] / "budget.html"


def project():
    out = {}
    for model in ("qwen", "fp"):
        rows = []
        for i, line in enumerate(archive(model), 1):
            source = read(line)["table"]
            require(source["meta"]["index"] == i, "unstable item order")
            table, unit = _table(source["reference"], [p[:4] for p in source["pairs"]])
            scores = [v for pair in sorted(table) for v in table[pair]]
            rows.append(" ".join(map(str, [unit, *scores])))
        out[model] = rows
    return json.dumps(out, separators=(",", ":"))


def verify(page=None):
    if page is None:
        page = PAGE.read_text(encoding="utf-8")
    resource(page, "style")
    resource(page, "script")
    marker = '<script type="application/json" id="archive">'
    require(page.count(marker) == 1, "one archive required")
    raw = page.split(marker)[1].split("</script>", 1)[0]
    require(raw == project(), "pair budget data mismatch")
    return dict(items=1000, exports=2, scores=180000, sha256=sha256(page.encode()).hexdigest())


if __name__ == "__main__":
    print(project())
