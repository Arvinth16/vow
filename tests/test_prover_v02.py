"""0.2 prover changes: lists of structs, unwrap_or on lists, calls inside quantifiers, well-defined requires."""
from __future__ import annotations

from vow.pipeline import compile_source
from vow.prover import prove


def statuses(src: str) -> dict[str, str]:
    c = compile_source(src)
    assert c.ok, [d.human() for d in c.diags]
    return {o.text: o.status for fp in prove(c.result) for o in fp.obligations}


def test_lists_of_structs_are_provable():
    src = """struct P {
  x: Int,
  y: Int,
}

fn xs_of(ps: List[P]) -> List[Int]
  ensures len(result) == len(ps)
  ensures forall i in range(0, len(ps)): result[i] == ps[i].x
{
  var out: List[Int] = []
  var i = 0
  while i < len(ps)
    invariant 0 <= i && i <= len(ps) && len(out) == i
    invariant forall j in range(0, i): out[j] == ps[j].x
    decreases len(ps) - i
  {
    out = push(out, ps[i].x)
    i += 1
  }
  out
}
"""
    assert set(statuses(src).values()) == {"proved"}


def test_unwrap_or_on_a_list_result_is_provable():
    src = """fn bump(xs: List[Int], i: Int) -> Result[List[Int], Str]
  ensures is_ok(result) ==> len(unwrap_or(result, xs)) == len(xs)
{
  if i < 0 || i >= len(xs) {
    return Err("index")
  }
  Ok(set(xs, i, xs[i] + 1))
}
"""
    assert set(statuses(src).values()) == {"proved"}


def test_call_inside_quantifier_is_not_one_shared_value():
    # Once a false refutation: the call's result was one fresh value shared by every j.
    src = """fn pos(x: Int) -> Bool
  ensures result == (x > 0)
{
  x > 0
}

fn all_pos(xs: List[Int]) -> Bool
  ensures result == (forall j in range(0, len(xs)): pos(xs[j]))
{
  var i = 0
  while i < len(xs)
    invariant 0 <= i && i <= len(xs)
    invariant forall j in range(0, i): pos(xs[j])
    decreases len(xs) - i
  {
    if !pos(xs[i]) {
      return false
    }
    i += 1
  }
  true
}
"""
    st = statuses(src)
    assert "refuted" not in st.values()
    assert st["ensures `result == (forall j in range(0, len(xs)): pos(xs[j]))`"] == "proved"


def test_requires_clauses_must_be_well_defined():
    src = "fn f(xs: List[Int]) -> Int\n  requires xs[0] > 0\n  ensures result > 0\n{\n  xs[0]\n}\n"
    c = compile_source(src)
    req = [o for fp in prove(c.result) for o in fp.obligations if o.line == 2]
    assert [o.status for o in req] == ["refuted"]
    ok = "fn g(xs: List[Int]) -> Int\n  requires len(xs) > 0\n  requires xs[0] > 0\n  ensures result > 0\n{\n  xs[0]\n}\n"
    assert set(statuses(ok).values()) == {"proved"}


def test_forall_requires_on_struct_lists_is_met_by_construction():
    # The maintenance benchmark's agents weakened contracts because filtering timed out here.
    import time
    from vow.pipeline import load_module
    from vow.proptest import test_function
    src = ("struct Line {\n  unit_cents: Int,\n  qty: Int,\n}\n\nfn subtotal(lines: List[Line]) -> Int\n"
           "  requires forall i in range(0, len(lines)): lines[i].unit_cents >= 0 && lines[i].qty > 0\n"
           "  ensures result >= 0\n{\n  var acc = 0\n  var i = 0\n  while i < len(lines)\n"
           "    invariant 0 <= i && i <= len(lines) && acc >= 0\n    decreases len(lines) - i\n  {\n"
           "    acc += lines[i].unit_cents * lines[i].qty\n    i += 1\n  }\n  acc\n}\n")
    c = compile_source(src)
    t = time.time()
    rep = test_function(c.result, load_module(c.python), "subtotal", 200)
    assert rep.status == "pass" and rep.rejected_inputs == 0 and time.time() - t < 5
