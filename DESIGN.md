---
schema: zaki-zzz/design-md@1
system: zaki-zzz-instrument-v1
posture: local-first-ml-reproducibility-lab
tokens:
  --zz-bg-stone: "#f6f7f4"
  --zz-surface: "#ffffff"
  --zz-surface-muted: "#edf1ed"
  --zz-pine: "#142f2d"
  --zz-ink: "#142825"
  --zz-ink-muted: "#4b5e58"
  --zz-lime: "#d6eb83"
  --zz-accent-ink: "#155e4b"
  --zz-rust-ink: "#993609"
  --zz-border: "#cdd7d0"
  --zz-border-strong: "#9db0a5"
  --zz-focus: "#0052a6"
radii:
  sm: "6px"
  md: "8px"
  lg: "12px"
shadows:
  cast_blur: "none"
typography:
  sans: 'system-ui, -apple-system, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif'
  mono: '"JetBrains Mono", "IBM Plex Mono", Consolas, ui-monospace, monospace'
  cjk_enhancement: "text-autospace: normal; text-spacing-trim: space-first"
  numeric: "font-variant-numeric: tabular-nums"
omitted:
  - bitmap-simsun-georgia-display-headings
  - blurred-drop-shadows
  - unverified-generalization-claims
---

# Veritas-Context-Lab Engineering & Interface Contract

> Concise machine-and-human design contract (`<= 110` lines) aligned with the `zaki-zzz` research lab identity.

## 1. Interactive Replay & Evidentiary Principles
- **Pinned Receipt Integrity**: Never alter files locked in `results/checksums.json` without full experimental regeneration; `python -B verify_results.py` must always pass byte-for-byte.
- **ISA-101 & Swiss Cartographic Clarity**: Replay explorers (`results/replay/*`) use neutral stone (`#f6f7f4`), `1px` crisp borders (`#cdd7d0`), `6px–12px` instrument radii, and zero blurred shadows.
- **Precision Sans/Mono Typography**: Never use `Georgia, "SimSun", serif` display headlines (which render jagged bitmap glyphs on Windows CJK). Use clean modern system sans with `text-autospace: normal; text-spacing-trim: space-first`, `:lang(zh)` `letter-spacing: 0`, and `tabular-nums` across all logit margin tables and token offsets.
- **WCAG 2.1 + APCA Contrast**: Light-surface green accents use `#155e4b` (`>= 7.5:1` AAA); dark result readouts (`#142f2d`) pair with high-contrast mint/lime (`>= 10.9:1` AAA).
