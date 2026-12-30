"""Validate the display projections and key contrasts offline."""
from design_gate import check_styles
import shutil
import subprocess
import unittest

from veritas import split_archive as stored


class SplitLinkTests(unittest.TestCase):
    def test_winner_in_every_layout(self):
        import json
        from proof_case import check_split_leaders

        doc = (stored.BASE.parent / "split.html").read_text(encoding="utf8")
        line, = [s for s in doc.splitlines() if s.startswith("const data=")]
        data = json.loads(line[len("const data="):-1])
        check_split_leaders(data)
        self.assertEqual(["".join(d[m][0] for m in "pms") for d in data["416"]],
                         ["JDJ", "III", "JDD"])
        data["416"][1]["s"][0] = "D"
        with self.assertRaisesRegex(ValueError, "split winner"):
            check_split_leaders(data)

    @unittest.skipUnless(shutil.which("node"), "requires Node.js")
    def test_reload_keeps_selection(self):
        doc = (stored.BASE.parent / "split.html").read_text(encoding="utf8")
        script = doc.split("<script>")[1].split("</script>")[0]
        harness = r"""
        const assert = require("node:assert/strict");
        const vm = require("node:vm");
        function openPage(hash, locked = false) {
          const controls = {};
          const modes = ["p", "m", "s"].map(mode => ({
            dataset: {mode}, setAttribute(k,v) {this[k] = v}
          }));
          const document = {
            documentElement: {},
            getElementById(id) {return controls[id] ??= {}},
            querySelectorAll() {return modes}
          };
          const location = {hash};
          const history = {replaceState(_,__,url) {
            if (locked) throw new Error("local history unavailable");
            location.hash = url;
          }};
          const events = {};
          vm.runInNewContext(source, {
            document, location, history,
            addEventListener: (k,fn) => events[k] = fn
          });
          const view = () => [
            document.documentElement.lang, Number(controls.item.value),
            modes.find(el => el["aria-pressed"] === "true").dataset.mode
          ];
          return {location, controls, modes, events, view};
        }
        const old = openPage("#zh");
        assert.deepEqual(old.view(), ["zh-CN",271,"m"]);
        old.controls.item.onchange({target:{value:"416"}});
        old.modes[2].onclick();
        old.controls.lang.onclick();
        assert.deepEqual(old.view(), ["en",416,"s"]);
        assert.deepEqual(openPage(old.location.hash).view(), old.view());
        assert.deepEqual(openPage("#en").view(), ["en",271,"m"]);
        for (const bad of ["", "#enough", "#zh/999/s", "#zh/416/x", "#zh/270/s/a"]) {
          assert.deepEqual(openPage(bad).view(), ["zh-CN",271,"m"]);
        }
        for (const id of [270,271,272,415,416,417]) {
          for (const mode of ["p","m","s"]) {
            for (const lang of ["zh","en"]) {
              old.location.hash = "#" + lang + "/" + id + "/" + mode;
              old.events.hashchange();
              assert.deepEqual(old.view(), [lang === "en" ? "en" : "zh-CN",id,mode]);
            }
          }
        }
        const local = openPage("#zh", true);
        local.modes[0].onclick();
        assert.deepEqual(local.view(), ["zh-CN",271,"p"]);
        """
        subprocess.run(["node", "-e", "const source = require('fs').readFileSync(0, 'utf8');" + harness],
                       input=script.encode(), check=True, timeout=15)


class OrderReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = stored.replay()

    def test_exposure(self):
        self.assertEqual(len(self.data["example"]), 64)
        self.assertEqual(len(self.data["first_A"]), 3)
        totals = 0
        for index, expected in (("1", "ABBA"), ("2", "BAAB"), ("3", "ABBA")):
            job = self.data["jobs"][index]
            self.assertEqual(job["order"], expected)
            self.assertEqual(job["calls"], 2520)
            self.assertEqual([(c["a"], c["b"], c["kind"]) for c in job["contrasts"]],
                             [(0, 1, "order"), (3, 2, "order"), (0, 3, "repeat"), (1, 2, "repeat")])
            self.assertEqual(len(job["slots"]), 4)
            for slot in job["slots"]:
                self.assertEqual(sorted(r["index"] for r in slot["rows"]),
                                 [270, 271, 272, 415, 416, 417])
                totals += len(slot["rows"])
        self.assertEqual(totals, 72)

    def test_correct_archive_and_live_distinction(self):
        old = stored.live.historical()[1]
        self.assertTrue(stored.example(old[271])["hidden"])
        self.assertTrue(stored.example(old[416])["hidden"])
        self.assertFalse(stored.example(old[270])["hidden"])
        with self.assertRaisesRegex(ValueError, "both executions"):
            stored.example(old[271], [])


    def test_display_styles_and_first_a_scores(self):
        base = stored.BASE.parent
        doc = (base / "split.html").read_text(encoding="utf8")
        css = doc.split("<style>")[1].split("</style>")[0]
        self.assertEqual(list(check_styles(css, (base/"DESIGN.md").read_text(encoding="utf8"))), [])
        cross = self.data["first_A"]
        self.assertEqual([c["table"]["logp"] for c in cross], [0, 2, 2])
        for c in cross:
            self.assertEqual(c["table"]["logits"], 0)
            self.assertEqual(c["table"]["winners"], 0)
