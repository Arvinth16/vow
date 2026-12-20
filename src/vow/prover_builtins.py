"""z3 semantics of Vow builtins. Builtins without an exact encoding become uninterpreted
functions (consistent but otherwise unknown), which keeps the prover sound."""
from __future__ import annotations

from typing import TYPE_CHECKING

import z3

from . import syntax as A
from .symvals import SymList, SymSum, Unsupported, Val, lift, lower, uid
from .vtypes import Ty

if TYPE_CHECKING:
    from .prover import Prover, State


PURE_OPAQUE = {"parse_int", "parse_float", "index_of", "min_of", "max_of", "get", "find"}


def _flat(args: list[Val]) -> list[z3.ExprRef]:
    out: list[z3.ExprRef] = []
    for a in args:
        a = lower(a)
        if isinstance(a, SymList):
            out += [a.arr, a.len]
        elif isinstance(a, z3.ExprRef):
            out.append(a)
        else:
            raise Unsupported("compound argument to an uninterpreted builtin")
    return out


def _uf(p: "Prover", name: str, args: list[Val], ret_sort: z3.SortRef) -> z3.ExprRef:
    args = _flat(args)
    sorts = [a.sort() for a in args]
    key = f"{name}:{','.join(str(s) for s in sorts)}->{ret_sort}"
    if key not in p.types.uf_cache:
        p.types.uf_cache[key] = z3.Function(f"vow_{name}_{len(p.types.uf_cache)}", *sorts, ret_sort)
    return p.types.uf_cache[key](*args)


def _recfun(p: "Prover", name: str) -> z3.FuncDeclRef:
    """sum/count over an array prefix, defined recursively so loop accumulators can be proved."""
    key = f"rec:{name}"
    if key not in p.types.uf_cache:
        f = z3.RecFunction(f"vow_{name}", z3.ArraySort(z3.IntSort(), z3.IntSort()), z3.IntSort(), z3.IntSort())
        arr, n = z3.Array("a", z3.IntSort(), z3.IntSort()), z3.Int("n")
        z3.RecAddDefinition(f, [arr, n], z3.If(n <= 0, 0, f(arr, n - 1) + arr[n - 1]))
        p.types.uf_cache[key] = f
    return p.types.uf_cache[key]


def _ret_type(p: "Prover", e: A.Call):
    t = p.r.types.get(id(e))
    if not isinstance(t, Ty):
        raise Unsupported("builtin with unresolved type")
    return t


def _consistent(p: "Prover", st: "State", e: A.Call, name: str, args: list[Val]):
    """A pure builtin returning Option/Result of a simple type: same inputs give the same output."""
    t = p.types.base(_ret_type(p, e))
    if t.name not in ("Option", "Result"):
        return None
    try:
        flat = _flat(args)
        vs = p.types.variants(t)
        tag = _uf(p, f"{name}.tag", args, z3.IntSort())
        payloads = {}
        for vname, ftys in vs:
            vals = []
            for i, ft in enumerate(ftys):
                vals.append(_uf(p, f"{name}.{vname}.{i}", args, p.types.sort(ft)))
            payloads[vname] = vals
    except Unsupported:
        return None
    del flat
    v = SymSum(str(t), [x[0] for x in vs], tag, payloads)
    st = p.assume(st, z3.And(tag >= 0, tag < len(vs)))
    for vname, ftys in vs:
        for val, ft in zip(payloads[vname], ftys):
            for f in p.types.refinement_facts(ft, val):
                st = p.assume(st, z3.Implies(v.is_(vname), f))
    return [(st, v)]


def _fresh_ret(p: "Prover", st: "State", e: A.Call, name: str = "", args: list[Val] | None = None):
    decl_effects = p.r.calls.get(id(e)) == "builtin" and name in PURE_OPAQUE
    if decl_effects and args is not None:
        res = _consistent(p, st, e, name, args)
        if res is not None:
            return res
    v, facts = p.types.fresh(_ret_type(p, e), "builtin")
    for f in facts:
        st = p.assume(st, f)
    return [(st, v)]


def builtin(p: "Prover", st: "State", e: A.Call, name: str, a: list[Val], check: bool) -> list:
    from .prover_expr import make_sum

    def ob(cond: z3.BoolRef):
        if check:
            p.check(st, cond, p.obligation(e, "builtin"))
        return p.assume(st, cond)

    if name == "len":
        xs = a[0]
        return [(st, xs.len if isinstance(xs, SymList) else z3.Length(xs))]
    if name == "push":
        xs, v = a
        return [(st, SymList(z3.Store(xs.arr, xs.len, lower(v)), xs.len + 1))]
    if name == "slice":
        xs, lo, hi = a
        n = xs.len if isinstance(xs, SymList) else z3.Length(xs)
        s2 = ob(z3.And(0 <= lo, lo <= hi, hi <= n))
        if isinstance(xs, SymList):
            k = z3.Int(uid("k"))
            return [(s2, SymList(z3.Lambda([k], xs.arr[k + lo]), hi - lo))]
        return [(s2, z3.SubString(xs, lo, hi - lo))]
    if name == "set":
        xs, i, v = a
        s2 = ob(xs.in_bounds(i))
        return [(s2, SymList(z3.Store(xs.arr, i, lower(v)), xs.len))]
    if name == "get":
        xs, i = a
        if not isinstance(xs, SymList):
            raise Unsupported("get on a map")
        t = _ret_type(p, e)
        some = make_sum(p, t, "Some", [lift(xs.arr[i])])
        return [(st, SymSum(some.key, some.variants, z3.If(xs.in_bounds(i), 0, 1), some.payloads))]
    if name == "contains":
        xs, v = a
        if not isinstance(xs, SymList):
            return [(st, z3.Contains(xs, v))]
        j = z3.Int(uid("j"))
        return [(st, z3.Exists([j], z3.And(xs.in_bounds(j), xs.arr[j] == lower(v))))]
    if name == "is_sorted":
        xs = a[0]
        i, j = z3.Int(uid("i")), z3.Int(uid("j"))
        return [(st, z3.ForAll([i, j], z3.Implies(z3.And(0 <= i, i <= j, j < xs.len), xs.arr[i] <= xs.arr[j])))]
    if name in ("sum", "count") and isinstance(a[0], SymList) and \
            a[0].arr.sort() == z3.ArraySort(z3.IntSort(), z3.IntSort()):
        xs = a[0]
        f = _recfun(p, name)
        arr = xs.arr if name == "sum" else z3.Lambda([k := z3.Int(uid("k"))], z3.If(xs.arr[k] == a[1], 1, 0))
        v = f(arr, xs.len)
        st2 = p.assume(st, v >= 0) if name == "count" else st
        return [(st2, v)]
    if name in ("min", "max"):
        x, y = a
        return [(st, z3.If(x <= y, x, y) if name == "min" else z3.If(x >= y, x, y))]
    if name == "abs":
        return [(st, z3.If(a[0] < 0, -a[0], a[0]))]
    if name in ("is_some", "is_ok"):
        return [(st, a[0].tag == 0)]  # type: ignore[union-attr]
    if name in ("is_none", "is_err"):
        return [(st, a[0].tag == 1)]  # type: ignore[union-attr]
    if name == "unwrap_or":
        o, d = a
        assert isinstance(o, SymSum)
        val = o.payloads[o.variants[0]][0]
        from .symvals import merge
        return [(st, merge(o.tag == 0, val, d))]      # merge raises Unsupported for values it can't join
    if name == "starts_with":
        return [(st, z3.PrefixOf(a[1], a[0]))]
    if name == "ends_with":
        return [(st, z3.SuffixOf(a[1], a[0]))]
    if name == "unreachable":
        ob(z3.BoolVal(False))
        return []
    if name == "pow":
        s2 = ob(a[1] >= 0)
        exp = z3.simplify(a[1])
        if z3.is_int_value(exp) and exp.as_long() <= 8:
            r: z3.ArithRef = z3.IntVal(1)
            for _ in range(exp.as_long()):
                r = r * a[0]
            return [(s2, r)]
        return [(s2, _uf(p, "pow", a, z3.IntSort()))]
    if name == "count":
        c = _uf(p, "count", a, z3.IntSort())
        return [(p.assume(st, c >= 0), c)]
    if name in ("sum", "product", "to_str", "lower", "upper", "trim", "reverse", "sorted",
                "is_permutation", "all_distinct", "join", "replace", "split", "chars"):
        t = _ret_type(p, e)
        if any(not isinstance(x, (z3.ExprRef, SymList)) for x in a):
            return _fresh_ret(p, st, e)
        if p.types.base(t).name == "List":
            es = p.types.sort(p.types.base(t).args[0])
            arr = _uf(p, name + ".arr", a, z3.ArraySort(z3.IntSort(), es))
            n = _uf(p, name + ".len", a, z3.IntSort())
            v = SymList(arr, n)
            st = p.assume(st, n >= 0)
            if name in ("sorted", "reverse") and isinstance(a[0], SymList):
                st = p.assume(st, n == a[0].len)
            return [(st, v)]
        try:
            sort = p.types.sort(t)
        except Unsupported:
            return _fresh_ret(p, st, e)
        v = _uf(p, name, a, sort)
        if name in ("replace", "split") and check:
            st = ob(a[1] != z3.StringVal(""))
        return [(st, v)]
    if name in ("map", "filter") and isinstance(a[0], SymList):
        es = p.types.sort(p.types.base(_ret_type(p, e)).args[0])
        res = SymList(_uf(p, name + ".arr", a, z3.ArraySort(z3.IntSort(), es)), _uf(p, name + ".len", a, z3.IntSort()))
        st = p.assume(st, res.len == a[0].len if name == "map" else z3.And(res.len >= 0, res.len <= a[0].len))
        return [(st, res)]
    if name == "fold":
        return [(st, _uf(p, "fold", a, p.types.sort(_ret_type(p, e))))]
    # opaque pure builtins are consistent; effectful ones yield an unconstrained value
    return _fresh_ret(p, st, e, name, a)
