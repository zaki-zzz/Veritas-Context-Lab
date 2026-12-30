"""Cross-check the offline browser enumeration against the budget solver."""
import json
from fractions import Fraction
import shutil
import subprocess
from unittest import TestCase, skipUnless

import design_gate
from veritas import budget_view as page
from veritas.pair_budget import rows


class BudgetViewTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = page.PAGE.read_text(encoding="utf-8")

    def test_local_bundle(self):
        css = page.resource(self.html, "style")
        design = (page.PAGE.parent / "DESIGN.md").read_text(encoding="utf-8")
        self.assertEqual(list(design_gate.check_styles(css, design)), [])
        self.assertIn("default-src 'none'", self.html)
        self.assertIn("connect-src 'none'", self.html)
        self.assertNotIn("unsafe-inline", self.html)
        self.assertIn('aria-live="polite"', self.html)
        self.assertEqual(page.verify(self.html)["scores"], 180000)

    def test_changed_scores_or_code_fail(self):
        with self.assertRaisesRegex(ValueError, "data mismatch"):
            page.verify(self.html.replace('{"qwen":["', '{"qwen":["1', 1))
        for tag in ("style", "script"):
            with self.assertRaisesRegex(ValueError, "checksum"):
                page.verify(self.html.replace(f"<{tag}>", f"<{tag}> ", 1))

    @skipUnless(shutil.which("node"), "Node is optional for offline Python replay")
    def test_all_2000_frontiers(self):
        script = page.resource(self.html, "script")
        data = self.html.split('id="archive">')[1].split("</script>")[0]
        harness = """
const inputs = %s;
for(const key of ["qwen", "fp"]){
  for(const raw of inputs[key]){
    const {unit,t,first,worst,groups}=module.exports.examine(raw);
    const gaps=groups.map(g=>String(g.best.gap));
    const costs=groups.map(g=>g.best.cost);
    const counts=groups.map(g=>g.count);
    console.log(JSON.stringify([String(unit),t,first,worst,gaps,costs,counts]));
  }
}
""" % data
        proc = subprocess.run(["node", "-"], input=(script + harness).encode(),
                              capture_output=True, check=True, timeout=60)
        observed = map(json.loads, proc.stdout.splitlines())
        expected = (r for model in ("qwen", "fp") for r in rows(model))
        for row, receipt in zip(expected, observed, strict=True):
            unit, target, first, worst, gaps, costs, counts = receipt
            with self.subTest(item=row["item"], model=row["model"]):
                self.assertEqual(counts, [1, 21, 101, 401, 945])
                self.assertEqual([target, first, worst],
                                 [row["target"], row["first_loss"], row["worst_cost"]])
                for i, w in enumerate(row["witnesses"] + [row["witnesses"][-1]]):
                    self.assertEqual((Fraction(int(gaps[i]), int(unit)), costs[i]),
                                     (Fraction(w["margin"]), w["changed"]))
