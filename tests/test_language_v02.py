"""0.2 language features: generic functions, function values and closures, and modules."""
from __future__ import annotations

from pathlib import Path

from vow.pipeline import compile_file, compile_source, load_module
from vow.prover import prove
from vow.verify import verify


def statuses(src: str) -> dict[str, str]:
    c = compile_source(src)
    assert c.ok, [d.human() for d in c.diags]
    return {o.text: o.status for fp in prove(c.result) for o in fp.obligations}


def errors(src: str) -> list[str]:
    return [d.message for d in compile_source(src).diags if d.severity == "error"]


FIRST = """fn first[T](xs: List[T]) -> Option[T]
  ensures len(xs) == 0 ==> is_none(result)
  ensures len(xs) > 0 ==> result == Some(xs[0])
{
  get(xs, 0)
}
"""


def test_generic_function_is_proved_for_every_element_type():
    assert set(statuses(FIRST).values()) == {"proved"}
    m = load_module(compile_source(FIRST).python)
    assert m.first(["a"]).value == "a" and m.first([1, 2]).value == 1


def test_generic_callers_get_the_callee_contract_at_their_type():
    src = FIRST + """
fn head_or_zero(xs: List[Int]) -> Int
  ensures len(xs) > 0 ==> result == xs[0]
{
  unwrap_or(first(xs), 0)
}
"""
    assert statuses(src)["ensures `len(xs) > 0 ==> result == xs[0]`"] == "proved"


def test_type_parameters_are_opaque():
    errs = errors("fn add[T](a: T, b: T) -> T\n  ensures true\n{\n  a + b\n}\n")
    assert any("`+` works on Int or Float, found `T`" in e for e in errs)


def test_closures_capture_values_not_variables():
    src = """fn adders(n: Nat) -> List[fn(Int) -> Int]
  ensures len(result) == n
{
  var out: List[fn(Int) -> Int] = []
  var i = 0
  while i < n
    invariant 0 <= i && i <= n && len(out) == i
    decreases n - i
  {
    let j = i
    out = push(out, fn(x: Int) -> Int { x + j })
    i += 1
  }
  out
}
"""
    assert set(statuses(src).values()) == {"proved"}
    m = load_module(compile_source(src).python)
    assert [f(100) for f in m.adders(3)] == [100, 101, 102]


def test_closure_rules():
    assert any("cannot capture `k`, which is a `var`" in e for e in errors(
        "fn f(n: Int) -> Int\n  ensures true\n{\n  var k = 1\n  let g = fn(x: Int) -> Int { x + k }\n  g(n)\n}\n"))
    assert any("`return` is not allowed inside a fn value" in e for e in errors(
        "fn f(xs: List[Int]) -> List[Int]\n  ensures true\n{\n  map(xs, fn(x: Int) -> Int { return x })\n}\n"))
    assert any("only pure functions can be passed as values" in e for e in errors(
        "fn s(x: Str) -> Unit\n  effects [io]\n{\n  print(x)\n}\n\n"
        "fn f(xs: List[Str]) -> List[Unit]\n  ensures true\n{\n  map(xs, s)\n}\n"))


def test_calls_through_a_function_value_are_deterministic_not_fresh():
    # Once a false refutation: two calls f(f(x)) were modelled as unrelated fresh values.
    src = ("fn twice(f: fn(Int) -> Int, x: Int) -> Int\n  ensures result == f(f(x))\n{\n  f(f(x))\n}\n")
    assert set(statuses(src).values()) == {"proved"}


def test_wrong_contract_on_a_function_parameter_is_refuted_and_tested():
    src = ("fn count_if(xs: List[Int], p: fn(Int) -> Bool) -> Nat\n  ensures result == len(xs)\n{\n"
           "  len(filter(xs, p))\n}\n")
    assert "refuted" in statuses(src).values()


def test_prover_never_counts_closure_bodies_as_proved():
    src = ("fn g(xs: List[Int]) -> List[Int]\n  ensures len(result) == len(xs)\n{\n"
           "  map(xs, fn(i: Int) -> Int { xs[i] })\n}\n")
    st = statuses(src)
    assert st["index `i` is within `0 <= i < len(xs)`"] == "unknown"


def test_modules(tmp_path: Path):
    (tmp_path / "geo").mkdir()
    (tmp_path / "geo" / "units.vow").write_text(
        "type Cm = Int where self >= 0\n\nfn cm(x: Int) -> Cm\n  requires x >= 0\n  ensures result == x\n{\n  Cm(x)\n}\n")
    (tmp_path / "geo" / "shapes.vow").write_text(
        "use geo::units\n\nfn double_cm(x: Cm) -> Cm\n  ensures result == 2 * x\n{\n  cm(2 * x)\n}\n")
    main = tmp_path / "main.vow"
    main.write_text("use geo::shapes\nuse geo::units\n\nfn four(x: Int) -> Int\n  requires x >= 0\n"
                    "  ensures result == 4 * x\n{\n  double_cm(double_cm(cm(x)))\n}\n")
    c = compile_file(main)
    assert c.ok, [d.message for d in c.diags]
    assert [f.name for f in c.result.program.fns()] == ["four"]     # only the file's own functions
    rec = verify(main)
    assert rec.verdict in ("PASS", "WARN") and {t["fn"] for t in rec.tests} == {"four"}
    assert all(o["status"] == "proved" for o in rec.obligations)
    assert load_module(c.python).four(3) == 12


def test_module_errors_point_at_the_use(tmp_path: Path):
    (tmp_path / "a.vow").write_text("use b\nfn a() -> Int\n  ensures result == 1\n{\n  1\n}\n")
    (tmp_path / "b.vow").write_text("use a\nfn b() -> Int\n  ensures result == 1\n{\n  1\n}\n")
    msgs = [d.message for d in compile_file(tmp_path / "a.vow").diags]
    assert any("cycle" in m for m in msgs)
    (tmp_path / "c.vow").write_text("use nowhere\nfn c() -> Int\n  ensures result == 1\n{\n  1\n}\n")
    assert any("not found" in d.message for d in compile_file(tmp_path / "c.vow").diags)
