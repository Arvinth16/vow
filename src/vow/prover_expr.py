"""Symbolic evaluation of Vow expressions (the prover's expression half)."""
from __future__ import annotations

from typing import TYPE_CHECKING

import z3

from . import syntax as A
from . import prover_builtins as PB
from .symvals import SymList, SymStruct, SymSum, Unsupported, Val, lift, lower, str_val, sym_eq, uid
from .vtypes import Ty

if TYPE_CHECKING:
    from .prover import Prover, State

Results = list


def eval_expr(p: "Prover", st: "State", e: A.Expr, check: bool) -> Results:
    if isinstance(e, A.IntLit):
        return [(st, z3.IntVal(e.value))]
    if isinstance(e, A.BoolLit):
        return [(st, z3.BoolVal(e.value))]
    if isinstance(e, A.StrLit):
        return [(st, str_val(e.value))]
    if isinstance(e, A.UnitLit):
        return [(st, None)]
    if isinstance(e, A.FloatLit):
        raise Unsupported("Float arithmetic")
    if isinstance(e, A.Hole):
        raise Unsupported("hole")
    if isinstance(e, A.Name):
        return [(st, name(p, st, e))]
    if isinstance(e, A.ListLit):
        t = p.r.types.get(id(e))
        if not isinstance(t, Ty) or not t.args:
            raise Unsupported("list of unknown type")
        sort = p.types.sort(t.args[0])
        out = []
        for s2, vals in p.eval_seq(st, e.items, check):
            arr = z3.Array(uid("lit"), z3.IntSort(), sort)
            for k, v in enumerate(vals):
                arr = z3.Store(arr, k, lower(v))
            out.append((s2, SymList(arr, z3.IntVal(len(vals)))))
        return out
    if isinstance(e, A.Field):
        if isinstance(e.obj, A.Name) and e.obj.id in p.r.enums and id(e.obj) not in p.r.types:
            return [(st, make_sum(p, Ty(e.obj.id), f"{e.obj.id}.{e.name}", []))]
        out = []
        for s2, v in p.eval(st, e.obj, check):
            if not isinstance(v, SymStruct):
                raise Unsupported("field of a non-struct")
            out.append((s2, v.fields[e.name]))
        return out
    if isinstance(e, A.Index):
        out = []
        for s2, (xs, i) in p.eval_seq(st, [e.obj, e.index], check):
            n = xs.len if isinstance(xs, SymList) else z3.Length(xs)
            if check:
                p.check(s2, z3.And(i >= 0, i < n), p.obligation(e, "index"))
            s3 = p.assume(s2, z3.And(i >= 0, i < n))
            if isinstance(xs, SymList):
                out.append((s3, lift(xs.arr[i])))
            else:
                out.append((s3, z3.SubString(xs, i, 1)))
        return out
    if isinstance(e, A.Unary):
        return [(s2, (z3.Not(v) if e.op == "!" else -v)) for s2, v in p.eval(st, e.operand, check)]
    if isinstance(e, A.Binary):
        return binary(p, st, e, check)
    if isinstance(e, A.Call):
        return call(p, st, e, check)
    if isinstance(e, A.StructLit):
        out = []
        names = [n for n, _ in e.fields]
        for s2, vals in p.eval_seq(st, [v for _, v in e.fields], check):
            sv = SymStruct(e.name, dict(zip(names, vals)))
            sd = p.r.structs[e.name]
            if check:
                for k, inv in enumerate(sd.invariants):
                    s3 = p.bind(s2, "self", sv, Ty(e.name))
                    p.check(s2, p.eval_bool(s3, inv, check=False), p.obligation(e, "struct-inv", k))
            out.append((s2, sv))
        return out
    if isinstance(e, A.IfExpr):
        out = []
        for s2, c in p.eval(st, e.cond, check):
            for cond, branch in ((c, e.then), (z3.Not(c), e.else_)):
                s3 = p.assume(s2, cond)
                if not p.feasible(s3.pc):
                    continue
                p.count_path()
                if branch is None:
                    out.append((s3, None))
                elif isinstance(branch, A.IfExpr):
                    out += p.eval(s3, branch, check)
                else:
                    out += p.exec_block(s3, branch)
        return out
    if isinstance(e, A.MatchExpr):
        return match(p, st, e, check)
    if isinstance(e, A.BlockExpr):
        return p.exec_block(st, e.block)
    if isinstance(e, A.Try):
        return try_(p, st, e, check)
    if isinstance(e, A.Quant):
        return quant(p, st, e, check)
    if isinstance(e, A.Lambda):
        opaque_closure(p, e)
        return [(st, z3.Const(uid("fn"), p.types.sort(p.r.types[id(e)])))]
    raise Unsupported(type(e).__name__)


def opaque_closure(p: "Prover", e: A.Lambda) -> None:
    """The prover does not look inside fn values: their obligations are left to run-time checks and tests,
    never counted as proved."""
    def walk(n: object) -> None:
        for o in p.r.obl_by_node.get(id(n), []):
            res = p.results.get(o.id)
            if res is not None and res.status != "refuted":
                res.status, res.reason = "unknown", "inside a fn value (checked at run time and by tests)"
        if isinstance(n, list):
            for x in n:
                walk(x)
        elif hasattr(n, "__dataclass_fields__"):
            for f in n.__dataclass_fields__:
                if f != "span":
                    walk(getattr(n, f))
    walk(e.body)
    p.opaque_nodes.add(id(e))


def name(p: "Prover", st: "State", e: A.Name) -> Val:
    if e.id in st.env:
        return st.env[e.id]
    if e.id == "None":
        t = p.r.types.get(id(e))
        return make_sum(p, t if isinstance(t, Ty) else Ty("Option", (Ty("Int"),)), "None", [])
    if p.r.calls.get(id(e)) == "fnref":
        return z3.Const(f"fn.{e.id}", p.types.sort(p.r.types[id(e)]))
    if e.id in p.r.consts:
        c = p.r.consts[e.id]
        res = p.eval(st, c.value, check=False)
        if len(res) != 1:
            raise Unsupported("branching constant")
        return res[0][1]
    raise Unsupported(f"unknown name {e.id}")


def make_sum(p: "Prover", t, variant: str, payload: list[Val]) -> SymSum:
    if not isinstance(t, Ty):
        raise Unsupported("sum of unknown type")
    b = p.types.base(t)
    vs = p.types.variants(b)
    names = [v[0] for v in vs]
    payloads = {}
    for vname, ftys in vs:
        if vname == variant:
            payloads[vname] = list(payload)
        else:
            vals = []
            for ft in ftys:
                try:
                    v, _ = p.types.fresh(ft, f"slot.{vname}")
                except Unsupported:
                    v = None
                vals.append(v)
            payloads[vname] = vals
    return SymSum(str(b), names, z3.IntVal(names.index(variant)), payloads)


def binary(p: "Prover", st: "State", e: A.Binary, check: bool) -> Results:
    op = e.op
    if op in ("&&", "||", "==>"):
        out = []
        for s2, l in p.eval(st, e.left, check):
            guard = l if op in ("&&", "==>") else z3.Not(l)
            s3 = p.assume(s2, guard)
            if p.feasible(s3.pc):
                r = p.combine(s3, p.eval(s3, e.right, check))
            else:
                r = z3.BoolVal(False)
            v = z3.And(l, r) if op == "&&" else (z3.Or(l, r) if op == "||" else z3.Implies(l, r))
            out.append((s2, v))
        return out
    out = []
    lt = p.r.types.get(id(e.left))
    if isinstance(lt, Ty) and p.types.base(lt).name == "Float":
        raise Unsupported("Float arithmetic")
    for s2, (a, b) in p.eval_seq(st, [e.left, e.right], check):
        if op == "==":
            out.append((s2, sym_eq(a, b)))
        elif op == "!=":
            out.append((s2, z3.Not(sym_eq(a, b))))
        elif op in ("<", "<=", ">", ">="):
            if isinstance(a, SymList):
                raise Unsupported("ordering of lists")
            out.append((s2, {"<": a < b, "<=": a <= b, ">": a > b, ">=": a >= b}[op]))
        elif op == "++":
            if isinstance(a, SymList):
                k = z3.Int(uid("k"))
                arr = z3.Lambda([k], z3.If(k < a.len, a.arr[k], b.arr[k - a.len]))
                out.append((s2, SymList(arr, a.len + b.len)))
            else:
                out.append((s2, z3.Concat(a, b)))
        elif op in ("+", "-", "*"):
            out.append((s2, {"+": a + b, "-": a - b, "*": a * b}[op]))
        elif op in ("/", "%"):
            if check:
                p.check(s2, b != 0, p.obligation(e, "div"))
            s3 = p.assume(s2, b != 0)
            out.append((s3, a / b if op == "/" else a % b))
        else:
            raise Unsupported(f"operator {op}")
    return out


def call(p: "Prover", st: "State", e: A.Call, check: bool) -> Results:
    kind = p.r.calls.get(id(e))
    out = []
    if kind == "variant":
        f = e.func
        assert isinstance(f, A.Field) and isinstance(f.obj, A.Name)
        for s2, vals in p.eval_seq(st, e.args, check):
            out.append((s2, make_sum(p, Ty(f.obj.id), f"{f.obj.id}.{f.name}", vals)))
        return out
    assert isinstance(e.func, A.Name)
    fname = e.func.id
    if kind in ("Some", "Ok", "Err"):
        t = p.r.types.get(id(e))
        for s2, vals in p.eval_seq(st, e.args, check):
            out.append((s2, make_sum(p, t, fname, vals)))
        return out
    if kind == "refine":
        for s2, (v,) in p.eval_seq(st, e.args, check):
            pred = p.refine_pred(Ty(fname), v)
            if check:
                p.check(s2, pred, p.obligation(e, "refine"))
            out.append((p.assume(s2, pred), v))
        return out
    if kind == "user":
        return user_call(p, st, e, check)
    if kind == "value":
        # Function values are pure, so a call is an uninterpreted function of the value and its arguments:
        # equal inputs give equal results, and nothing else is assumed.
        fv = name(p, st, e.func)
        ret_t = p.r.types[id(e)]
        sort = p.types.sort(ret_t)
        for s2, vals in p.eval_seq(st, e.args, check):
            v = PB._uf(p, f"apply.{fv.sort()}", [fv] + vals, sort)
            for f in p.types.refinement_facts(ret_t, v):
                s2 = p.assume(s2, f)
            out.append((s2, v))
        return out
    for s2, vals in p.eval_seq(st, e.args, check):
        out += PB.builtin(p, s2, e, fname, vals, check)
    return out


def generic_binding(p: "Prover", callee: A.FnDecl, e: A.Call) -> dict:
    """What each type parameter of a generic callee stands for at this call."""
    out: dict = {}

    def match_ref(tr: A.TypeRef, t) -> None:
        if tr.name in callee.tparams and not tr.args:
            out.setdefault(tr.name, t)
        elif isinstance(t, Ty) and t.name == tr.name and len(t.args) == len(tr.args):
            for a, b in zip(tr.args, t.args):
                match_ref(a, b)
    for prm, arg in zip(callee.params, e.args):
        match_ref(prm.type, p.r.types.get(id(arg)))
    match_ref(callee.ret, p.r.types.get(id(e)))
    missing = [tp for tp in callee.tparams if tp not in out]
    if missing:
        raise Unsupported(f"cannot tell what {missing} stand for in this call to {callee.name}")
    return out


def user_call(p: "Prover", st: "State", e: A.Call, check: bool) -> Results:
    assert isinstance(e.func, A.Name)
    callee = p.r.fns[e.func.id]
    if not callee.tparams:
        return _user_call(p, st, e, check, callee)
    binding = generic_binding(p, callee, e)
    saved = p.types.tsubst
    p.types.tsubst = {**saved, **binding}
    try:
        return _user_call(p, st, e, check, callee)
    finally:
        p.types.tsubst = saved


def _user_call(p: "Prover", st: "State", e: A.Call, check: bool, callee: A.FnDecl) -> Results:
    out = []
    for s2, args in p.eval_seq(st, e.args, check):
        env = {pp.name: a for pp, a in zip(callee.params, args)}
        tys = {pp.name: p.types.ref(pp.type) for pp in callee.params}
        from .prover import State
        cs = State(env, tys, s2.pc)
        p.depth += 1
        try:
            if check:
                for k, r in enumerate(callee.requires):
                    p.check(s2, p.eval_bool(cs, r, check=False), p.obligation(e, "requires", k))
            same_scc = p.fn is not None and callee.name in p.r.scc_of.get(p.fn.name, frozenset())
            if check and same_scc and callee.decreases is not None and p.fn.decreases is not None:
                own = State(dict(p.params), {pp.name: p.types.ref(pp.type) for pp in p.fn.params}, s2.pc)
                m_now = p.eval_value(own, p.fn.decreases)
                m_new = p.eval_value(cs, callee.decreases)
                p.check(s2, z3.And(m_new >= 0, m_new < m_now), p.obligation(e, "decreases"))
            for r in callee.requires:
                s2 = p.assume(s2, p.eval_bool(cs, r, check=False))
            ret_t = p.types.ref(callee.ret)
            res, facts = call_value(p, callee, args, ret_t)
            s3 = s2
            for f in facts:
                s3 = p.assume(s3, f)
            if p.depth <= 3:
                env2 = dict(env); env2["result"] = res
                tys2 = dict(tys); tys2["result"] = ret_t
                cs2 = State(env2, tys2, s3.pc)
                for ens in callee.ensures:
                    s3 = p.assume(s3, p.eval_bool(cs2, ens, check=False))
        finally:
            p.depth -= 1
        out.append((s3, res))
    return out


def call_value(p: "Prover", callee: A.FnDecl, args: list, ret_t) -> tuple:
    """The value of a call. A pure function's result is an uninterpreted function of its arguments, so
    equal arguments give equal results, also inside a quantifier where the arguments depend on the bound
    variable. Otherwise (effects, or a result z3 can't hold) a fresh value, which is only sound outside
    quantifiers."""
    if not callee.effects:
        try:
            flat = [lower(a) for a in args]
            b = p.types.base(ret_t)
            if b.name == "Unit":
                return None, []
            if b.name == "List":
                es = p.types.sort(b.args[0])
                v = SymList(PB._uf(p, f"call.{callee.name}.arr", flat, z3.ArraySort(z3.IntSort(), es)),
                            PB._uf(p, f"call.{callee.name}.len", flat, z3.IntSort()))
                return v, [v.len >= 0] + p.types.refinement_facts(ret_t, v)
            v = lift(PB._uf(p, f"call.{callee.name}", flat, p.types.sort(ret_t)))
            return v, p.types.refinement_facts(ret_t, v)
        except Unsupported:
            pass
    if p.quant_depth > 0:
        raise Unsupported(f"call to {callee.name} inside a quantifier")
    return p.types.fresh(ret_t, f"{callee.name}()")


def pattern(p: "Prover", pat: A.Pattern, v: Val) -> tuple[z3.BoolRef, dict]:
    if pat.kind == "wild":
        return z3.BoolVal(True), {}
    if pat.kind == "bind":
        return z3.BoolVal(True), {pat.name: v}
    if pat.kind == "lit":
        lit = pat.lit
        if isinstance(lit, A.IntLit):
            return v == lit.value, {}  # type: ignore[operator]
        if isinstance(lit, A.BoolLit):
            return (v if lit.value else z3.Not(v)), {}  # type: ignore[arg-type]
        if isinstance(lit, A.StrLit):
            return v == str_val(lit.value), {}  # type: ignore[operator]
        if isinstance(lit, A.Unary) and isinstance(lit.operand, A.IntLit):
            return v == -lit.operand.value, {}  # type: ignore[operator]
        raise Unsupported("pattern literal")
    if not isinstance(v, SymSum):
        raise Unsupported("constructor pattern on a non-enum value")
    conds = [v.is_(pat.name)]
    binds: dict = {}
    for sub, pv in zip(pat.args, v.payloads[pat.name]):
        c, b = pattern(p, sub, pv)
        conds.append(c)
        binds.update(b)
    return z3.And(*conds), binds


def match(p: "Prover", st: "State", e: A.MatchExpr, check: bool) -> Results:
    out = []
    for s2, v in p.eval(st, e.scrutinee, check):
        prev = []
        for arm in e.arms:
            cond, binds = pattern(p, arm.pattern, v)
            taken = z3.And(cond, *[z3.Not(x) for x in prev]) if prev else cond
            prev.append(cond)
            s3 = p.assume(s2, taken)
            if not p.feasible(s3.pc):
                continue
            p.count_path()
            for n, bv in binds.items():
                s3 = p.bind(s3, n, bv, p.r.types.get(id(arm), Ty("Int")))
            out += p.eval(s3, arm.body, check)
    return out


def try_(p: "Prover", st: "State", e: A.Try, check: bool) -> Results:
    out = []
    fn = p.fn
    assert fn is not None
    ret_t = p.types.ref(fn.ret)
    for s2, v in p.eval(st, e.expr, check):
        if not isinstance(v, SymSum):
            raise Unsupported("? on a non-sum value")
        good, bad = ("Ok", "Err") if "Ok" in v.variants else ("Some", "None")
        s_bad = p.assume(s2, v.is_(bad))
        if p.feasible(s_bad.pc):
            payload = v.payloads[bad]
            p.do_return(s_bad, make_sum(p, ret_t, bad, payload))
        s_good = p.assume(s2, v.is_(good))
        if p.feasible(s_good.pc):
            out.append((s_good, v.payloads[good][0]))
    return out


def quant(p: "Prover", st: "State", e: A.Quant, check: bool) -> Results:
    p.quant_depth += 1
    try:
        return _quant(p, st, e, check)
    finally:
        p.quant_depth -= 1


def _quant(p: "Prover", st: "State", e: A.Quant, check: bool) -> Results:
    dom = e.domain
    out = []
    if isinstance(dom, A.Call) and isinstance(dom.func, A.Name) and dom.func.id == "range":
        for s2, (lo, hi) in p.eval_seq(st, dom.args, check):
            i = z3.Int(uid(e.var))
            inner = p.bind(s2, e.var, i, Ty("Int"))
            guard = z3.And(lo <= i, i < hi)
            body = p.eval_bool(p.assume(inner, guard), e.body, check)
            q = z3.ForAll([i], z3.Implies(guard, body)) if e.kind == "forall" else \
                z3.Exists([i], z3.And(guard, body))
            out.append((s2, q))
        return out
    for s2, xs in p.eval(st, dom, check):
        if not isinstance(xs, SymList):
            raise Unsupported("quantifier over a non-list")
        j = z3.Int(uid("j"))
        t = p.r.types.get(id(dom))
        et = t.args[0] if isinstance(t, Ty) and t.args else Ty("Int")
        inner = p.bind(s2, e.var, lift(xs.arr[j]), et)
        guard = xs.in_bounds(j)
        body = p.eval_bool(p.assume(inner, guard), e.body, check)
        q = z3.ForAll([j], z3.Implies(guard, body)) if e.kind == "forall" else \
            z3.Exists([j], z3.And(guard, body))
        out.append((s2, q))
    return out
