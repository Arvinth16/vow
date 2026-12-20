"""Score every run against the hidden tests and write bench/results.json + bench/RESULTS.md."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE / sys.argv[1] if len(sys.argv) > 1 else HERE   # e.g. `python score_all.py haiku`
SETS = {
    "runs": ["allocate", "round_half_even", "compare_versions", "lower_bound", "longest_subarray_sum",
             "spiral_order", "next_permutation", "parse_duration", "shipping_cost", "normalize_path"],
    "runs_hard": ["semver_compare", "add_months", "iso_week", "ipv4_strict", "csv_split", "roman_to_int",
                  "uk_income_tax", "glob_match", "word_wrap", "format_cents"],
    "runs_large": ["process_ledger", "eval_expr", "token_bucket", "text_justify", "bowling_score"],
}


def score(runs: str, cond: str, task: str) -> dict:
    sol = ROOT / runs / cond / task / "solution.py"
    if not sol.exists():
        return {"task": task, "passed": 0, "total": 1, "error": "no solution.py"}
    out = subprocess.run([sys.executable, str(HERE / "hidden" / "run_hidden.py"), task, str(sol)],
                         capture_output=True, text=True, timeout=300)
    try:
        return json.loads(out.stdout)
    except json.JSONDecodeError:
        return {"task": task, "passed": 0, "total": 1, "error": out.stderr[-500:]}


def table(runs: str) -> tuple[dict, list[str]]:
    tasks = SETS[runs]
    conds = [c.name for c in sorted((ROOT / runs).iterdir()) if c.is_dir()]
    results = {c: {t: score(runs, c, t) for t in tasks} for c in conds}
    lines = ["| Task | " + " | ".join(conds) + " |", "|---|" + "---|" * len(conds)]
    totals = {c: [0, 0.0] for c in conds}
    for t in tasks:
        row = [f"`{t}`"]
        for c in conds:
            r = results[c][t]
            ok = r["passed"] == r["total"]
            totals[c][0] += ok
            totals[c][1] += r["passed"] / r["total"]
            row.append(("PASS" if ok else "**FAIL**") + f" ({r['passed']}/{r['total']})")
        lines.append("| " + " | ".join(row) + " |")
    lines.append("| **Fully correct** | " + " | ".join(f"**{totals[c][0]}/{len(tasks)}**" for c in conds) + " |")
    lines.append("| Hidden tests passed (mean) | " +
                 " | ".join(f"{100 * totals[c][1] / len(tasks):.1f}%" for c in conds) + " |")
    return results, lines


def main() -> None:
    all_results, md = {}, []
    for runs in SETS:
        if not (ROOT / runs).exists():
            continue
        res, lines = table(runs)
        all_results[runs] = res
        title = {"runs": "Easy", "runs_hard": "Hard", "runs_large": "Large (multi-rule)"}[runs]
        md += [f"## {title} set", ""] + lines + [""]
    (ROOT / "results.json").write_text(json.dumps(all_results, indent=2) + "\n")
    (ROOT / "RESULTS.md").write_text("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
