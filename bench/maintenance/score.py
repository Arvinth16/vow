"""Score maintenance runs: python bench/maintenance/score.py RUNS_DIR

RUNS_DIR holds <model>/<condition>/<task>/ folders as the agents left them. A Vow run is rebuilt from its
.vow source with the current compiler (standalone); a Python run is scored as written. Writes
bench/maintenance/results.json and prints a Markdown table.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
TASKS = ["ledger", "booking", "pricing", "inventory"]
CONDS = ["plain", "port", "vow"]


def solution(run: Path, cond: str, task: str) -> tuple[Path | None, str]:
    if cond != "vow":
        p = run / f"{task}.py"
        return (p, "") if p.exists() else (None, "no .py file")
    src = run / f"{task}.vow"
    if not src.exists():
        return None, "no .vow file"
    out = Path(tempfile.mkdtemp(prefix="vow-maint-")) / f"{task}.py"
    r = subprocess.run([sys.executable, "-m", "vow.cli", "build", str(src), "--standalone", "-o", str(out)],
                       capture_output=True, text=True, cwd=run)
    return (out, "") if r.returncode == 0 else (None, "does not compile: " + r.stderr.strip()[:200])


def score(sol: Path, task: str) -> dict:
    r = subprocess.run([sys.executable, "-I", str(HERE / "hidden" / "run_hidden.py"), task, str(sol)],
                       capture_output=True, text=True, timeout=600)
    try:
        return json.loads(r.stdout)
    except json.JSONDecodeError:
        return {"passed": 0, "total": 1, "error": r.stderr[-300:]}


def main() -> None:
    runs = Path(sys.argv[1])
    results: dict = {}
    for model in sorted(p.name for p in runs.iterdir() if p.is_dir()):
        for cond in CONDS:
            for task in TASKS:
                d = runs / model / cond / task
                if not d.exists():
                    continue
                sol, err = solution(d, cond, task)
                res = score(sol, task) if sol else {"passed": 0, "total": 1, "error": err}
                results.setdefault(model, {}).setdefault(cond, {})[task] = res
    (HERE / "results.json").write_text(json.dumps(results, indent=2) + "\n")
    for model, conds in results.items():
        print(f"\n### {model}\n")
        print("| Task | " + " | ".join(c for c in CONDS if c in conds) + " |")
        print("|---|" + "---|" * len(conds))
        tot = {c: [0, 0.0] for c in conds}
        for task in TASKS:
            row = [f"`{task}`"]
            for c in CONDS:
                if c not in conds or task not in conds[c]:
                    continue
                r = conds[c][task]
                ok = r["passed"] == r["total"]
                tot[c][0] += ok
                tot[c][1] += r["passed"] / r["total"]
                row.append(("PASS" if ok else "**FAIL**") + f" ({r['passed']}/{r['total']})")
            print("| " + " | ".join(row) + " |")
        print("| **Fully correct** | " + " | ".join(f"**{tot[c][0]}/{len(conds[c])}**" for c in CONDS if c in conds) + " |")
        print("| Hidden tests passed (mean) | " + " | ".join(f"{100 * tot[c][1] / len(conds[c]):.1f}%" for c in CONDS
                                                         if c in conds) + " |")


if __name__ == "__main__":
    main()
