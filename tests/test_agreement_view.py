"""Cross-check every grouping shown by the standalone page."""
from collections import Counter
import json
import shutil
import subprocess
from unittest import TestCase, skipUnless

import design_gate
from veritas import agreement_view as view
from veritas.layout_agreement import layouts


class AgreementView(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = view.PAGE.read_text(encoding="utf-8")

    def test_all_embedded_scores(self):
        result = view.verify(self.page)
        self.assertEqual((result["tables"], result["scores"]), (18, 1800))

    def test_payload_and_style_are_bound(self):
        for tag in ("script", "style"):
            bad = self.page.replace(f"<{tag}>", f"<{tag}> ", 1)
            with self.assertRaisesRegex(ValueError, "checksum"):
                view.verify(bad)

    def test_local_and_accessible(self):
        css = view.resource(self.page, "style")
        design = (view.ROOT / "DESIGN.md").read_text(encoding="utf-8")
        self.assertEqual(list(design_gate.check_styles(css, design)), [])
        self.assertIn("connect-src 'none'", self.page)
        self.assertIn("default-src 'none'", self.page)
        self.assertNotIn("unsafe-inline", self.page)
        self.assertIn('role="status"', self.page)

    @skipUnless(shutil.which("node"), "Node is optional for local Python replay")
    def test_all_partner_histograms(self):
        script = view.resource(self.page, "script")
        harness = """
const {compare, byKey, fields} = module.exports;
const counts = {};
for (const lane of [1,2]) {
  for (const item of [270,271,272,415,416,417]) {
    const {changes, n, keys} = compare(String(item),String(lane));
    const bounds = fields.map(key => byKey(changes,key).lower);
    counts[lane+'/'+item] = {n, keys, bounds};
  }
}
console.log(JSON.stringify(counts));
"""
        output = subprocess.run(["node", "-"], input=(script + harness).encode(),
                                capture_output=True, check=True, timeout=45)
        results = json.loads(output.stdout)
        plans = layouts()
        fields = [()] + [(i,) for i in range(10)]
        fields += [(i, j) for i in range(10) for j in range(i + 1, 10)]
        self.assertEqual(len(results), 12)
        self.assertEqual(len(fields), 56)

        def winners(row):
            v = list(map(int, row[:-1]))
            for p in plans:
                values = [v[10*i+j] for i, j in enumerate(p)]
                best = max(values)
                yield tuple(i for i, x in enumerate(values) if x == best)

        original, one, two = view.project()
        for i, table in original.items():
            left = list(winners(table))
            for lane, source in enumerate((one, two), 1):
                right = list(winners(source[i]))
                result = results[f"{lane}/{i}"]
                n = sum(a != b for a, b in zip(left, right, strict=True))
                self.assertEqual(n, result["n"])
                bounds = []
                for field in fields:
                    ids = [tuple(p[j] for j in field) for p in plans]
                    a = Counter(zip(ids, left, strict=True))
                    b = Counter(zip(ids, right, strict=True))
                    bounds.append(len(plans) - sum((a & b).values()))
                self.assertEqual(bounds, result["bounds"])
                size = len(fields[bounds.index(n)])
                keys = ["".join(chr(65 + j) for j in f) for f, count in zip(fields, bounds)
                        if len(f) == size and count == n]
                self.assertEqual(keys, result["keys"])
