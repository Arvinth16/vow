"""Rebuild every benchmark Vow solution with the current compiler and score it against the hidden tests.

    python scripts/rebuild_bench.py            # write solution_built.py next to each solution.vow
    python scripts/rebuild_bench.py --check    # build into a temp dir, score, exit 1 on any failure

`solution.py` in each run folder is kept exactly as the agent submitted it (the benchmark's record);
`solution_built.py` is what the current compiler makes from the same `.vow` source.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from vow.codegen_py import generate  # noqa: E402
from vow.pipeline import compile_file  # noqa: E402

RUNTIME = (ROOT / "src" / "vow" / "runtime.py").read_text(encoding="utf-8")


def sources() -> list[Path]:
    return sorted(p for p in (ROOT / "bench").glob("**/vow/*/solution.vow"))


def build(src: Path, out: Path) -> str:
    c = compile_file(str(src))
    if not c.ok:
        return "; ".join(d.message for d in c.diags)
    code = generate(c.result, RUNTIME)  # type: ignore[arg-type]
    rel = src.relative_to(ROOT).as_posix()
    out.write_text(code.replace(str(src), rel), encoding="utf-8")
    return ""


def score(task: str, sol: Path) -> dict:
    p = subprocess.run([sys.executable, "-I", str(ROOT / "bench" / "hidden" / "run_hidden.py"), task, str(sol)],
                       capture_output=True, text=True, timeout=600)
    try:
        return json.loads(p.stdout)
    except json.JSONDecodeError:
        return {"passed": 0, "total": 1, "error": p.stderr[-300:]}


def main() -> int:
    check = "--check" in sys.argv
    quiet = "--quiet" in sys.argv
    tmp = Path(tempfile.mkdtemp(prefix="vow-bench-"))
    bad = 0
    for src in sources():
        task = src.parent.name
        out = (tmp / f"{src.parent.parent.parent.name}_{task}.py") if check else src.with_name("solution_built.py")
        err = build(src, out)
        r = {"passed": 0, "total": 1, "error": err} if err else score(task, out)
        ok = r["passed"] == r["total"]
        bad += not ok
        if not quiet or not ok:
            print(f"{'PASS' if ok else 'FAIL'} {src.relative_to(ROOT)} ({r['passed']}/{r['total']})"
                  + (f" {r.get('error', '')}" if not ok else ""))
    print(f"{len(sources()) - bad}/{len(sources())} benchmark solutions pass their hidden tests")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
