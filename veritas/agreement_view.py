"""Check the offline layout viewer against the published score components."""
import base64
from hashlib import sha256
import json
from pathlib import Path
import re

from . import split_live
from .calibration_audit import require
from .primary_replay import BASE
from .split_receipts import FILES
from .split_replay import scores

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "agreement.html"


def project():
    """Decimal strings avoid loss of exactness in a browser's JSON parser."""
    sources = [split_live.historical()[1]]
    for lane, digest in FILES.items():
        path = BASE / f"mixed-{lane}.json"
        raw = path.read_bytes()
        require(sha256(raw).hexdigest() == digest, "receipt digest")
        items = json.loads(raw)["data"]["items"]
        sources.append({r["live"]["table"]["meta"]["index"]: r["live"] for r in items})
    result = []
    for rows in sources:
        require(set(rows) == set(split_live.ITEMS), "wrong item set")
        table = {}
        for i in split_live.ITEMS:
            values, scale = scores(rows[i])
            table[str(i)] = [str(v) for v in values + [scale]]
        result.append(table)
    return result


def resource(page, tag):
    parts = re.findall(rf"<{tag}>(.*?)</{tag}>", page, flags=re.S)
    require(len(parts) == 1, f"expected one {tag}")
    text = parts[0]
    digest = base64.b64encode(sha256(text.encode()).digest()).decode()
    require(f"{tag}-src 'sha256-{digest}'" in page, f"{tag} checksum mismatch")
    return text


def verify(page=None):
    if page is None:
        page = PAGE.read_text(encoding="utf-8")
    resource(page, "style")
    script = resource(page, "script")
    prefix = "const data="
    require(script.count(prefix) == 1, "missing tables")
    embedded, _ = json.JSONDecoder().raw_decode(script.split(prefix)[1])
    require(embedded == project(), "embedded scores differ from receipts")
    count = sum(len(row) - 1 for table in embedded for row in table.values())
    return dict(tables=sum(map(len, embedded)), scores=count,
                sha256=sha256(page.encode()).hexdigest())
