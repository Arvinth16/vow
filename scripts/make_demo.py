"""Record the README demo: run real `vow` commands and write their output as an animated SVG.

    python scripts/make_demo.py      # writes docs/assets/demo.svg

Nothing in the picture is typed by hand: every output line is what the command printed on this run.
"""
from __future__ import annotations

import html
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "assets" / "demo.svg"

# (command shown, argv run, at most this many output lines)
SCENES = [
    ("vow verify examples/buggy_average.vow", ["verify", "examples/buggy_average.vow"], 8),
    ("vow verify examples/weak_contract.vow", ["verify", "examples/weak_contract.vow"], 8),
    ("vow verify examples/accumulate.vow", ["verify", "examples/accumulate.vow"], 8),
]

W, LINE, TOP, PAD = 980, 21, 52, 22
FONT = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
TYPE_S, LINE_S, PAUSE_S = 1.1, 0.12, 2.6


def colour(line: str) -> str:
    s = line.strip()
    if s.startswith("$"):
        return "#9aa5b1"
    if "REFUTED" in s or "FAIL" in s:
        return "#ff6b6b"
    if s.startswith("VERDICT: PASS"):
        return "#5af78e"
    if s.startswith("VERDICT: WARN") or s.startswith("survivor"):
        return "#ffb86b"
    if s.startswith("counterexample") or s.startswith("minimal input"):
        return "#ffb86b"
    return "#e6e6e6"


def run(argv: list[str]) -> list[str]:
    p = subprocess.run([sys.executable, "-m", "vow.cli", *argv], cwd=ROOT, capture_output=True, text=True,
                       timeout=300, env={"PYTHONPATH": str(ROOT / "src"), "PATH": "/usr/bin:/bin"})
    lines = [l for l in p.stdout.splitlines() if not l.startswith("vow verify")]
    return [l[:118] + ("…" if len(l) > 118 else "") for l in lines]


def main() -> None:
    # Each scene clears the screen: lines are (text, appear_at, scene_index).
    scenes = []
    t = 0.4
    for shown, argv, cap in SCENES:
        out = run(argv)[:cap]
        items = [(f"$ {shown}", t, True)]
        t += TYPE_S + 0.5
        for l in out:
            items.append((l, t, False))
            t += LINE_S
        end = t + PAUSE_S
        scenes.append((items, end))
        t = end + 0.3
    total = t
    rows = max(len(items) for items, _ in scenes)
    h = TOP + rows * LINE + 20

    css, body = [], []
    start = 0.0
    for si, (items, end) in enumerate(scenes):
        for li, (text, at, is_cmd) in enumerate(items):
            cls = f"s{si}l{li}"
            a, b = 100 * at / total, 100 * end / total
            css.append(f"@keyframes {cls}{{0%,{a:.3f}%{{opacity:0}}{a + 0.05:.3f}%,{b:.3f}%{{opacity:1}}"
                       f"{min(b + 0.05, 100):.3f}%,100%{{opacity:0}}}}"
                       f".{cls}{{opacity:0;animation:{cls} {total:.2f}s linear infinite}}")
            y = TOP + li * LINE
            esc = html.escape(text)
            if is_cmd:
                # Typing effect: a clip rectangle that widens in steps over TYPE_S.
                chars = len(text)
                ta, tb = 100 * at / total, 100 * (at + TYPE_S) / total
                css.append(f"@keyframes t{cls}{{0%,{ta:.3f}%{{width:0}}{tb:.3f}%,100%{{width:{W}px}}}}"
                           f"#c{cls} rect{{animation:t{cls} {total:.2f}s steps({chars}) infinite}}")
                body.append(f'<clipPath id="c{cls}"><rect x="0" y="{y - 16}" height="22" width="0"/></clipPath>')
                body.append(f'<text class="{cls}" clip-path="url(#c{cls})" x="{PAD}" y="{y}" fill="{colour(text)}"'
                            f' xml:space="preserve">{esc}</text>')
            else:
                body.append(f'<text class="{cls}" x="{PAD}" y="{y}" fill="{colour(text)}" xml:space="preserve">'
                            f'{esc}</text>')
        start = end

    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" '
           f'font-family="{FONT}" font-size="14">\n'
           f'<title>vow verify: a refuted division, a weak contract caught by mutation audit, a fully proved '
           f'function</title>\n<style>{"".join(css)}</style>\n'
           f'<rect width="{W}" height="{h}" rx="12" fill="#0f1419"/>\n'
           '<circle cx="24" cy="22" r="6" fill="#ff5f56"/><circle cx="44" cy="22" r="6" fill="#ffbd2e"/>'
           '<circle cx="64" cy="22" r="6" fill="#27c93f"/>\n'
           f'<text x="{W // 2}" y="27" fill="#6b7785" font-size="13" text-anchor="middle">'
           'vow verify: proofs, property tests, mutation audit</text>\n' + "\n".join(body) + "\n</svg>\n")
    OUT.write_text(svg, encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)} ({total:.1f}s loop, {len(svg) // 1024} KB)")


if __name__ == "__main__":
    main()
