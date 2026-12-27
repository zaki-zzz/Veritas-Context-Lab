"""Optional source-backed labels for the frozen 200 calibration questions only."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from .calibration import LABELS, cohort
from .cohort import SOURCE


def _rows(data, ids):
    try:
        import duckdb
    except (ImportError, OSError):
        raise ValueError("DuckDB is required for source-backed calibration replay") from None

    try:
        with duckdb.connect(":memory:") as db:
            # Query the exact bytes hashed above. Reopening a path can resolve a
            # different file or expand a directory name containing glob syntax.
            db.read_parquet(BytesIO(data)).create_view("pinned_source")
            return db.execute(
                "SELECT question_id, answer_index, answer FROM pinned_source "
                "WHERE question_id IN (SELECT unnest(?))", [ids]
            ).fetchall()
    except Exception:
        # DuckDB diagnostics may expose local paths, SQL arguments or row values.
        raise ValueError("DuckDB could not query the pinned in-memory Parquet data") from None


def load_labels(path: Path) -> dict[int, int]:
    """Verify the source and join by question ID, independent of Parquet row order."""
    try:
        data = path.read_bytes()
    except (OSError, ValueError):
        raise ValueError("cannot read the local calibration source") from None
    if sha256(data).hexdigest() != SOURCE:
        raise ValueError("unexpected calibration source SHA-256 digest")

    try:
        ids = [qid for qid, _ in cohort()]
    except (OSError, ValueError):
        raise ValueError("cannot verify the frozen calibration manifest") from None
    if (len(ids) != 200 or any(type(q) is not int or q < 0 for q in ids)
            or len(set(ids)) != 200):
        raise ValueError("expected 200 distinct calibration IDs in the manifest")

    expected = set(ids)
    labels = {}
    for qid, index, letter in _rows(data, ids):
        if type(qid) is not int or qid not in expected:
            raise ValueError("unexpected calibration question ID")
        if qid in labels:
            raise ValueError("duplicate calibration question ID")
        if type(index) is not int or not 0 <= index < len(LABELS):
            raise ValueError("invalid calibration answer index")
        if type(letter) is not str or letter != LABELS[index]:
            raise ValueError("calibration answer letter and index disagree")
        labels[qid] = index
    if labels.keys() != expected:
        raise ValueError("missing calibration question IDs")
    return {qid: labels[qid] for qid in ids}
