"""Offline regression checks for the small, fixed Veritas browser bundle."""
from html.parser import HTMLParser
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent
SCRIPTS = ["tables.js", "engine.js", "workbench.js"]
POLICY = {
    "default-src": "'none'", "script-src": "'self'", "style-src": "'self'",
    "img-src": "data:", "base-uri": "'none'", "form-action": "'none'",
    "connect-src": "'none'",
}


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.policies = []
        self.scripts = []
        self.styles = []
        self.errors = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "meta" and values.get("http-equiv", "").lower() == "content-security-policy":
            if self.scripts or self.styles:
                self.errors.append("CSP must precede the resources")
            self.policies.append(sorted(part.split() for part in values.get("content", "").split(";") if part.strip()))
        if tag == "script":
            self.scripts.append(values.get("src"))
            if "defer" not in values or "async" in values:
                self.errors.append("scripts must execute in document order with defer")
        if tag == "link" and values.get("rel") == "stylesheet":
            self.styles.append(values.get("href"))
        if tag in ("base", "style") or any(k.startswith("on") or k == "style" for k in values):
            self.errors.append("unexpected base or inline resource")


def check_styles(css, design):
    """Inspect flat rules, including rules inside the project's media blocks."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S).lower()
    if re.search(r"@import|url\s*\(|gradient\s*\(|drop-shadow\s*\(|\b(?:georgia|simsun)\b", css):
        yield "unexpected resource, display font or blurred decoration"
    tokens = dict(re.findall(r'(--zz-[\w-]+):\s*"(#[0-9a-f]{6})"', design.lower()))
    if not {"--zz-pine", "--zz-lime", "--zz-bg-stone", "--zz-focus"} <= tokens.keys():
        yield "missing DESIGN.md palette"
    needed = {":root": {**tokens, "text-autospace": "normal", "text-spacing-trim": "space-first",
                        "font-variant-numeric": "tabular-nums", "background": "var(--zz-bg-stone)"},
              ":lang(zh)": {"letter-spacing": "0"},
              ":focus-visible": {"outline": "3px solid var(--zz-focus)"}}
    for selector, block in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        selector = selector.strip()
        rules = {k.strip(): v.strip() for k, _, v in
                 (part.partition(":") for part in block.split(";") if ":" in part)}
        for key, val in rules.items():
            if key in needed.get(selector, {}) and val == needed[selector][key]:
                del needed[selector][key]
            if key in tokens and (selector != ":root" or val != tokens[key]):
                yield f"{selector} overrides {key}"
            if key.endswith("radius") and not set(val.split()) <= {"0", "6px", "8px", "12px"}:
                yield f"{selector} uses an unsupported radius"
            if key in ("box-shadow", "text-shadow") and val != "none":
                yield f"{selector} uses a shadow"
            if key == "letter-spacing" and val.startswith("-"):
                yield f"{selector} has negative spacing"
            if key == "outline" and val.startswith(("none", "0")):
                yield f"{selector} disables the focus outline"
            if not key.startswith("--") and re.search(r"#d6eb83|var\(--zz-lime\)", val):
                bg = rules.get("background-color", rules.get("background"))
                if key in ("background", "background-color"):
                    if rules.get("color") not in ("var(--zz-pine)", "#142f2d"):
                        yield f"{selector} needs dark ink on lime"
                elif bg not in ("var(--zz-pine)", "var(--zz-obsidian)", "#142f2d", "#0f1716"):
                    yield f"{selector} needs a dark background for lime"
    for selector, missing in needed.items():
        for key in missing:
            yield f"{selector} needs {key}"


def check(root=ROOT):
    folder = root / "stability"
    page = Page()
    page.feed((folder / "index.html").read_text(encoding="utf8"))
    page.close()
    yield from page.errors
    if page.policies != [sorted([key, value] for key, value in POLICY.items())]:
        yield "unexpected CSP"
    if page.scripts != SCRIPTS or page.styles != ["style.css"]:
        yield "expected local scripts and stylesheet in order"
    for filename in SCRIPTS:
        path = folder / filename
        if not path.is_file() or not path.stat().st_size or path.is_symlink():
            yield f"missing or invalid local file {filename}"
    yield from check_styles((folder / "style.css").read_text(encoding="utf8"),
                            (root / "DESIGN.md").read_text(encoding="utf8"))


if __name__ == "__main__":
    failures = list(check())
    if failures:
        sys.exit("\n".join(failures))
    print("PASS stability design and offline resources")
