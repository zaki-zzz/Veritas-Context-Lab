"""Exercise the optional calibration join with synthetic labels and no DuckDB."""
from hashlib import sha256
from pathlib import Path
import sys
import unittest
from unittest.mock import MagicMock, Mock, patch

from veritas import calibration_labels as reader


class CalibrationLabelsTest(unittest.TestCase):
    def setUp(self):
        data = b"local test snapshot"
        self.path = Mock(spec=Path)
        self.path.read_bytes.return_value = data
        self.driver = MagicMock()
        self.db = self.driver.connect.return_value.__enter__.return_value
        self.result = self.db.execute.return_value.fetchall
        for guard in (patch.object(reader, "SOURCE", sha256(data).hexdigest()),
                      patch.dict(sys.modules, {"duckdb": self.driver})):
            guard.start()
            self.addCleanup(guard.stop)
        self.ids = [qid for qid, _ in reader.cohort()]
        self.rows = [(q, i % 10, "ABCDEFGHIJ"[i % 10]) for i, q in enumerate(self.ids)]
        self.result.return_value = self.rows[::-1]

    def test_query_and_join_by_id(self):
        labels = reader.load_labels(self.path)
        self.assertEqual(list(labels), self.ids)
        self.assertTrue(all(labels[q] == i for q, i, _ in self.rows))
        self.path.read_bytes.assert_called_once_with()
        snapshot, = self.db.read_parquet.call_args.args
        self.assertEqual(snapshot.getvalue(), self.path.read_bytes.return_value)
        query, parameters = self.db.execute.call_args.args
        self.assertEqual(" ".join(query.split()),
                         "SELECT question_id, answer_index, answer FROM pinned_source "
                         "WHERE question_id IN (SELECT unnest(?))")
        self.assertEqual(parameters, [self.ids])
        self.assertEqual(len(set(self.ids)), 200)

    def test_hash_before_manifest_or_sql(self):
        self.path.read_bytes.return_value = b"other snapshot"
        with patch.object(reader, "cohort") as cohort:
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                reader.load_labels(self.path)
            cohort.assert_not_called()
        self.driver.connect.assert_not_called()

    def test_manifest_must_be_pinned_and_unique(self):
        with patch.object(reader, "cohort", side_effect=ValueError("private detail")):
            with self.assertRaisesRegex(ValueError, "frozen calibration manifest"):
                reader.load_labels(self.path)
        for ids in (self.ids[:-1], self.ids[:-1]+self.ids[:1], self.ids[:-1]+[True]):
            with patch.object(reader, "cohort", return_value=[(q, "") for q in ids]):
                with self.assertRaisesRegex(ValueError, "200 distinct"):
                    reader.load_labels(self.path)
        self.driver.connect.assert_not_called()

    def test_missing_duplicate_and_unexpected_ids(self):
        for rows, reason in [
            (self.rows[:-1], "missing"),
            (self.rows[:-1]+self.rows[:1], "duplicate"),
            (self.rows+[(-1, 0, "A")], "unexpected"),
            ([(float(self.ids[0]), 0, "A")]+self.rows[1:], "unexpected"),
        ]:
            self.result.return_value = rows
            with self.assertRaisesRegex(ValueError, reason):
                reader.load_labels(self.path)

    def test_validate_both_key_fields(self):
        for key, letter, reason in [
            (False, "A", "index"), (0.0, "A", "index"), (-1, "J", "index"),
            (10, "K", "index"), (None, "A", "index"), (0, "B", "disagree"),
            (0, None, "disagree"), (0, "a", "disagree"), (0, "A ", "disagree"),
        ]:
            self.result.return_value = [(self.ids[0], key, letter)]+self.rows[1:]
            with self.assertRaisesRegex(ValueError, reason):
                reader.load_labels(self.path)

    def test_optional_driver(self):
        with patch.dict(sys.modules, {"duckdb": None}):
            with self.assertRaisesRegex(ValueError, "DuckDB is required"):
                reader.load_labels(self.path)

    def test_diagnostics_do_not_echo_private_details(self):
        for target, reason in [(self.result, "could not query"), (self.path.read_bytes, "cannot read")]:
            target.side_effect = OSError("private detail")
            with self.assertRaisesRegex(ValueError, reason) as ctx:
                reader.load_labels(self.path)
            self.assertNotIn("private detail", str(ctx.exception))
            self.assertTrue(ctx.exception.__suppress_context__)


if __name__ == "__main__":
    unittest.main()
