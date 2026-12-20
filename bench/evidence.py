"""Collect the verification evidence each Vow solution ships with (re-runs `vow verify --json`)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
VOW = HERE.parent / ".venv" / "bin" / "vow"


def evidence(vow_file: Path) -> dict:
    out = subprocess.run([str(VOW), "verify", str(vow_file), "--json", "-n", "100"], capture_output=True,
                         text=True, timeout=1200)
    rec = json.loads(out.stdout)
    obs = rec["obligations"]
    proved = sum(o["status"] == "proved" for o in obs)
    killed = total = 0
    for a in rec["audit"]:
        n = a["total"] - len(a.get("equivalent", []))
        if a["score"] is not None and n > 0:
            total += n
            killed += n - len(a["survivors"])
    return {"verdict": rec["verdict"], "obligations": len(obs), "proved": proved,
            "functions": len(rec["tests"]), "tested_inputs": sum(t["valid_inputs"] for t in rec["tests"]),
            "examples": sum(t["examples_run"] for t in rec["tests"]),
            "mutants": total, "mutants_killed": killed,
            "contract_lines": sum(1 for line in vow_file.read_text().splitlines()
                                  if line.strip().startswith(("requires", "ensures", "invariant", "example")))}


def _one(key_file):
    key, f = key_file
    try:
        return key, evidence(f)
    except Exception as e:  # noqa: BLE001
        return key, {"error": str(e)[:200]}


def main() -> None:
    from concurrent.futures import ProcessPoolExecutor
    root = HERE / sys.argv[1] if len(sys.argv) > 1 else HERE
    jobs = []
    for runs in ["runs", "runs_hard", "runs_large"]:
        base = root / runs / "vow"
        if base.exists():
            jobs += [(f"{runs}/{d.name}", d / "solution.vow") for d in sorted(base.iterdir())
                     if (d / "solution.vow").exists()]
    rows = {}
    with ProcessPoolExecutor(max_workers=8) as pool:
        for key, row in pool.map(_one, jobs):
            rows[key] = row
            print(key, row, file=sys.stderr)
    (root / "evidence.json").write_text(json.dumps(rows, indent=2) + "\n")
    ok = [r for r in rows.values() if "error" not in r]
    tot = {k: sum(r[k] for r in ok) for k in ["obligations", "proved", "tested_inputs", "examples", "mutants",
                                              "mutants_killed", "contract_lines", "functions"]}
    print(json.dumps({"solutions": len(ok), **tot,
                      "proved_pct": round(100 * tot["proved"] / max(1, tot["obligations"]), 1),
                      "mutation_score_pct": round(100 * tot["mutants_killed"] / max(1, tot["mutants"]), 1),
                      "verdicts": {v: sum(r["verdict"] == v for r in ok) for v in ("PASS", "WARN", "FAIL")}},
                     indent=2))


if __name__ == "__main__":
    main()
