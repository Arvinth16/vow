#!/usr/bin/env python3
"""Claude Code Stop hook: block "done" while any changed .vow file fails `vow verify`, or any changed
Python file with `@contract` functions (from vow.port) fails `vow port`.

Reads the hook payload on stdin. Finds .vow and .py files changed in the git working tree (or modified in
the last two hours outside git), runs `vow verify` / `vow port` on each, and if any verdict is FAIL,
prints the receipt to stderr and exits 2 so Claude keeps working. Exits 0 otherwise, and never
blocks twice in a row (stop_hook_active), so it can't trap a session.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path


def deleted_locks(root: Path) -> list[str]:
    """Lock files git tracks that are now gone: deleting one is a way to dodge `vow lock`."""
    try:
        out = subprocess.run(["git", "ls-files", "--deleted"], cwd=root, capture_output=True, text=True,
                             timeout=10)
    except (OSError, subprocess.SubprocessError):
        return []
    return [p for p in out.stdout.splitlines() if p.endswith(".vow.lock")] if out.returncode == 0 else []


def changed_files(root: Path) -> list[Path]:
    try:
        out = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all"], cwd=root,
                             capture_output=True, text=True, timeout=10)
        if out.returncode == 0:
            files = []
            for line in out.stdout.splitlines():
                path = line[3:].split(" -> ")[-1].strip().strip('"')
                if path.endswith((".vow", ".py")) and (root / path).is_file():
                    files.append(root / path)
            return files
    except (OSError, subprocess.SubprocessError):
        pass
    cutoff = time.time() - 7200
    return [p for p in list(root.rglob("*.vow")) + list(root.rglob("*.py"))
            if p.stat().st_mtime > cutoff and ".git" not in p.parts and ".venv" not in p.parts][:40]


def uses_vow_port(p: Path) -> bool:
    try:
        text = p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    return "vow.port" in text and "@contract" in text


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, OSError):
        payload = {}
    if payload.get("stop_hook_active"):
        return 0
    vow = shutil.which("vow")
    if vow is None:
        return 0
    root = Path(payload.get("cwd") or os.getcwd())
    failures = [f"{p}: a committed contract lock was deleted. Restore it (`git checkout -- {p}`); "
                "only a human may drop a lock." for p in deleted_locks(root)]
    for f in changed_files(root):
        if f.suffix == ".py" and not uses_vow_port(f):
            continue
        cmd = "verify" if f.suffix == ".vow" else "port"
        try:
            res = subprocess.run([vow, cmd, str(f), "-n", "100"], capture_output=True, text=True,
                                 timeout=180, cwd=root)
        except subprocess.TimeoutExpired:
            failures.append(f"{f}: `vow {cmd}` did not finish in 180s. Look for code that does not "
                            "terminate; do not make the file slower to verify to get past this check.")
            continue
        if res.returncode == 1:
            failures.append(res.stdout.strip() or res.stderr.strip())
    if not failures:
        return 0
    print("vow FAILED for changed files. Fix the code (not the contracts) before finishing:\n",
          file=sys.stderr)
    print("\n\n".join(failures), file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
