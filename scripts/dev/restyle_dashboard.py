"""One-off codemod: map the old dashboard palette onto the minimalist tokens.

Deliberately mechanical and reviewable: it only rewrites class strings, never data or
logic. Anything unmatched is reported so it can be fixed by hand rather than guessed.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

PAGES = Path("dashboard/src")

# Order matters: longer/more specific patterns first.
RULES: list[tuple[str, str]] = [
    # Text ramp
    ("text-slate-950", "text-atlas-ink"),
    ("text-slate-200", "text-atlas-fg"),
    ("text-slate-300", "text-atlas-fg"),
    ("text-slate-400", "text-atlas-muted"),
    ("text-slate-500", "text-atlas-faint"),
    ("text-slate-600", "text-atlas-faint"),
    # Semantic text
    ("text-rose-200", "text-atlas-stop"),
    ("text-rose-300", "text-atlas-stop"),
    ("text-emerald-200", "text-atlas-ok"),
    ("text-emerald-300", "text-atlas-ok"),
    ("text-amber-200", "text-atlas-warn"),
    ("text-amber-300", "text-atlas-warn"),
    ("text-amber-100/80", "text-atlas-warn/80"),
    ("text-sky-200", "text-atlas-info"),
    ("text-sky-300", "text-atlas-info"),
    ("text-violet-300", "text-atlas-mock"),
    ("text-cyan-300", "text-atlas-accent"),
    # Surfaces
    ("bg-rose-400/10", "bg-atlas-stop/5"),
    ("bg-emerald-400/10", "bg-atlas-ok/5"),
    ("bg-amber-400/10", "bg-atlas-warn/5"),
    ("bg-sky-400/10", "bg-atlas-info/5"),
    ("bg-slate-500/10", "bg-atlas-raised"),
    ("bg-atlas-ink/70", "bg-atlas-ink"),
    ("bg-atlas-ink/60", "bg-atlas-ink"),
    ("bg-atlas-ink/50", "bg-atlas-raised"),
    ("bg-atlas-ink/40", "bg-atlas-raised"),
    ("bg-atlas-panel", "bg-atlas-raised"),
    ("bg-atlas-line/60", "bg-atlas-raised"),
    # Borders
    ("border-rose-400/30", "border-atlas-stop/30"),
    ("border-emerald-400/30", "border-atlas-ok/30"),
    ("border-amber-400/30", "border-atlas-warn/30"),
    ("border-sky-400/30", "border-atlas-info/30"),
    ("border-slate-500/40", "border-atlas-line-strong"),
    ("border-atlas-accent/30", "border-atlas-accent/40"),
    ("border-atlas-accent/60", "border-atlas-accent/60"),
    # Radii: flatten pills and oversized corners
    ("rounded-xl", "rounded-card"),
    ("rounded-lg", "rounded-md"),
    ("rounded-full border", "rounded border"),
    ("rounded-full bg-atlas-line", "rounded-full bg-atlas-line"),
    # Type scale
    ("text-3xl", "text-xl"),
    ("text-lg", "text-base"),
    ("text-sm", "text-[13px]"),
    ("text-xs", "text-2xs"),
    ("tracking-[0.16em]", "tracking-label"),
    ("tracking-[0.18em]", "tracking-label"),
    ("tracking-[0.22em]", "tracking-label"),
    ("tracking-wide", "tracking-label"),
]

# Font-weight/size combos that made labels shout; calmed in one place.
CALM = [
    ("text-2xs font-semibold uppercase tracking-label", "label"),
    ("text-2xs font-medium uppercase tracking-label", "label"),
    ("text-2xs font-semibold tracking-label", "label"),
]

UNMATCHED = re.compile(
    r"(?:text|bg|border|from|to|ring)-(?:slate|rose|emerald|amber|sky|violet|cyan|teal|blue|"
    r"indigo|fuchsia|pink|lime|orange|yellow|purple|green|red|gray|zinc|neutral|stone)-\d"
)


def transform(text: str) -> tuple[str, list[str]]:
    warnings: list[str] = []
    original = text
    for source, target in RULES:
        if source == target:
            continue
        text = text.replace(source, target)
    for source, target in CALM:
        text = text.replace(source, target)
    if text != original:
        for match in UNMATCHED.findall(text):
            warnings.append(match)
    return text, warnings


def main() -> int:
    changed_files = 0
    total_warnings: list[str] = []
    for path in sorted(PAGES.rglob("*.tsx")):
        source = path.read_text(encoding="utf-8")
        updated, warnings = transform(source)
        if warnings:
            total_warnings.extend(f"{path}: {w}" for w in sorted(set(warnings)))
        if updated != source:
            path.write_text(updated, encoding="utf-8")
            changed_files += 1
            print(f"rewrote {path}")
    print(f"\n{changed_files} files rewritten")
    if total_warnings:
        print("\nUNMAPPED COLOURS (fix by hand):")
        for line in total_warnings:
            print(" ", line)
        return 1
    print("no unmapped colour utilities remain")
    return 0


if __name__ == "__main__":
    sys.exit(main())
