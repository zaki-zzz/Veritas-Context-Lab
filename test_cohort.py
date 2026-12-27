from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from veritas.cohort import MANIFEST, rebuild, select, verify


class CohortTests(unittest.TestCase):
    def test_eligibility_and_dedup(self):
        options = list("ABCDEFGHIJ")
        def item(k, name="a b", opts=options, idx=0, answer="A"):
            return (k, name, opts, idx, answer, "math")
        rows = [item(3,"a\nb"), item(1), item(0, "    "), item(2,"c",options[:9]),
                item(5,"d",["X"]*10), item(6,"e",idx=1), item(7,"f",idx=True)]
        self.assertEqual([v[0] for v in select(rows)], [1])
        self.assertEqual(select(rows), select(rows[::-1]))
        with self.assertRaises(ValueError):
            select(rows + rows[:1])

    def test_disjoint_and_ordered(self):
        text = MANIFEST.read_text(encoding="utf-8")
        info = verify(text)
        self.assertEqual(info["counts"], {"calibration":200, "evaluation":1000})
        self.assertEqual(sum(info["evaluation_categories"].values()),1000)
        lines = text.splitlines()
        for col in (1,3,4):
            trial = lines.copy()
            cells = trial[201].split("\t")
            cells[col] = lines[1].split("\t")[col]
            trial[201] = "\t".join(cells)
            with self.assertRaisesRegex(ValueError, "duplicate"):
                verify("\n".join(trial))
        lines[1], lines[2] = lines[2], lines[1]
        with self.assertRaisesRegex(ValueError, "rank"):
            verify("\n".join(lines))
        with self.assertRaises(ValueError):
            verify(text.splitlines()[0])

    def test_wrong_source_rejected_before_optional_reader(self):
        with TemporaryDirectory() as tmp:
            file = Path(tmp)/"wrong.parquet"
            file.write_bytes(b"invalid")
            with self.assertRaisesRegex(ValueError, "digest"):
                rebuild(file)
