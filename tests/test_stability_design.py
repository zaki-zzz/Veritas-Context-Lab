"""Mutate disposable copies to check the static design gate."""
from pathlib import Path
import shutil
import tempfile
import unittest

import design_gate as gate


class StabilityDesignTests(unittest.TestCase):
    def test_shipped_page(self):
        self.assertEqual(list(gate.check()), [])

    def test_markup_and_resources(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            folder = root / "stability"
            folder.mkdir()
            shutil.copy(gate.ROOT / "DESIGN.md", root)
            for filename in ["index.html", "style.css", *gate.SCRIPTS]:
                shutil.copy(gate.ROOT / "stability" / filename, folder)
            page = folder / "index.html"
            html = page.read_text(encoding="utf8")
            self.assertEqual(list(gate.check(root)), [])
            for old, new in [
                ("connect-src 'none'", "connect-src *"),
                ("script-src 'self'", "script-src 'self' 'unsafe-inline'"),
                ("engine.js", "https://example.org/engine.js"),
                ("<body>", '<body onload="something()">'),
                ("<script defer", "<script async"),
                ("style.css", "../style.css"),
            ]:
                with self.subTest(new=new):
                    page.write_text(html.replace(old, new), encoding="utf8")
                    self.assertTrue(list(gate.check(root)))
            page.write_text(html, encoding="utf8")
            (folder / "engine.js").unlink()
            self.assertTrue(list(gate.check(root)))

    def test_typography_focus_contrast_and_geometry(self):
        css = (gate.ROOT / "stability/style.css").read_text(encoding="utf8")
        design = (gate.ROOT / "DESIGN.md").read_text(encoding="utf8")
        for key in [":focus-visible", ":lang(zh)", "text-autospace", "text-spacing-trim",
                    "font-variant-numeric", "--zz-focus"]:
            with self.subTest(missing=key):
                self.assertTrue(list(gate.check_styles(css.replace(key, "removed"), design)))
        for rule in ["color:var(--zz-lime)", "border:1px solid #d6eb83",
                     "background:#d6eb83;color:white", "letter-spacing:-.1px",
                     "box-shadow:0 0 10px black", "text-shadow:0 1px gray",
                     "outline:none", "border-radius:18px", "font-family:Georgia",
                     "background:url(fallback.png)", "--zz-pine:#fff"]:
            with self.subTest(added=rule):
                self.assertTrue(list(gate.check_styles(css + "a{" + rule + "}", design)))
