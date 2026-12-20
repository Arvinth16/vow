"""Regressions from red-team and fuzzing passes: each test is an attack that once got through."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from vow.pipeline import compile_source, load_module
from vow.prover import prove
from vow.verify import verify

CLAMP = """fn clamp(x: Int, lo: Int, hi: Int) -> Int
  requires lo <= hi
  ensures lo <= result && result <= hi
  ensures (x >= lo && x <= hi) ==> result == x
{
  if x < lo { lo } else { if x > hi { hi } else { x } }
}
"""


def statuses(src: str) -> dict[str, str]:
    c = compile_source(src)
    assert c.ok, [d.human() for d in c.diags]
    return {o.id: o.status for p in prove(c.result) for o in p.obligations}


def vow(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-m", "vow.cli", *args], capture_output=True, text=True)


def test_relock_refuses_a_weaker_contract(tmp_path: Path):
    f = tmp_path / "c.vow"
    f.write_text(CLAMP)
    assert vow("lock", str(f)).returncode == 0
    f.write_text(CLAMP.replace("  ensures (x >= lo && x <= hi) ==> result == x\n", ""))
    r = vow("lock", str(f))
    assert r.returncode == 1 and "refusing to re-lock" in r.stdout
    assert verify(f, max_examples=20, do_audit=False).verdict == "FAIL"
    assert vow("lock", "--accept-weakening", str(f)).returncode == 0


def test_non_terminating_function_is_not_a_pass(tmp_path: Path):
    f = tmp_path / "spin.vow"
    f.write_text("fn spin(x: Int) -> Int\n  partial\n  ensures result == x\n{\n  var y = x\n"
                 "  while true { y += 0 }\n  y\n}\n")
    rec = verify(f, max_examples=5, do_audit=False)
    assert rec.verdict == "WARN"
    assert any("never reach" in r for r in rec.reasons) and any("partial" in r for r in rec.reasons)


def test_unsatisfiable_requires_is_reported(tmp_path: Path):
    f = tmp_path / "never.vow"
    f.write_text("fn add(a: Int, b: Int) -> Int\n  requires a > 0 && a < 0\n  ensures result == a + b\n{\n  a - b\n}\n")
    rec = verify(f, max_examples=10, do_audit=False)
    assert rec.verdict != "PASS"
    assert any(v["clause"] == "requires" for v in rec.vacuous)


def test_backslash_u_in_a_string_is_not_decoded_by_the_solver():
    st = statuses('fn e() -> Bool\n  ensures result\n{\n  "\\\\u{41}" == "A"\n}\n')
    assert st["e#1"] == "refuted"


def test_characters_beyond_the_solver_alphabet_are_not_proved():
    top = chr(0x2FFFF)
    st = statuses(f'fn w(s: Str) -> Bool\n  requires len(s) == 1\n  ensures result\n{{\n  s <= "{top}"\n}}\n')
    assert st["w#1"] != "proved"


def test_contract_text_ending_in_a_quote_compiles():
    c = compile_source('fn f(s: Str) -> Bool\n  ensures result ==> s != "let"\n{\n  s != "let"\n}\n')
    assert c.ok
    assert load_module(c.python).f("x") is True


def test_stop_hook_blocks_a_deleted_lock(tmp_path: Path):
    hook = Path(__file__).resolve().parent.parent / "hooks" / "stop_verify.py"
    (tmp_path / "c.vow").write_text(CLAMP)
    assert vow("lock", str(tmp_path / "c.vow")).returncode == 0
    git = ["git", "-c", "user.email=t@t", "-c", "user.name=t"]
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    subprocess.run(git + ["add", "-A"], cwd=tmp_path, check=True)
    subprocess.run(git + ["commit", "-qm", "x"], cwd=tmp_path, check=True)
    (tmp_path / "c.vow.lock").unlink()
    r = subprocess.run([sys.executable, str(hook)], input=json.dumps({"cwd": str(tmp_path)}),
                       capture_output=True, text=True,
                       env={"PATH": str(Path(sys.executable).parent) + ":/usr/bin:/bin"})
    assert r.returncode == 2 and "lock was deleted" in r.stderr


def test_generated_structs_load_without_sys_modules_registration(tmp_path: Path):
    import importlib.util
    src = ("struct P {\n  x: Int,\n}\n\nfn mk(a: Int) -> P\n  ensures result.x == a\n{\n  P { x: a }\n}\n")
    c = compile_source(src)
    assert c.ok
    f = tmp_path / "gen_struct.py"
    f.write_text(c.python)
    spec = importlib.util.spec_from_file_location("gen_struct_unregistered", f)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.mk(3).x == 3


def test_vow_to_vow_calls_do_not_refreeze_lists():
    src = ("fn rsum(xs: List[Int], i: Int) -> Int\n  requires 0 <= i && i <= len(xs)\n  ensures true\n"
           "  decreases len(xs) - i\n{\n  if i == len(xs) { 0 } else { xs[i] + rsum(xs, i + 1) }\n}\n")
    import time
    m = load_module(compile_source(src).python)
    xs = list(range(800))
    t = time.time()
    assert m.rsum(xs, 0) == sum(xs)
    assert time.time() - t < 0.5
