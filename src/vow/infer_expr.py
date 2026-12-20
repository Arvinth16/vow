"""Expression type inference for the checker (split out to keep files small)."""
from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from . import syntax as A
from . import exhaust
from .pretty import expr as show
from .vtypes import (BOOL, FLOAT, INT, NAT, NEVER, STR, UNIT, Subst, T, Ty, TVar, builtin_overloads,
                    builtin_names, fresh)

if TYPE_CHECKING:
    from .checker import Checker

COMPARE = ("==", "!=", "<", "<=", ">", ">=")


def infer_expr(c: "Checker", e: A.Expr, expected: Optional[T]) -> T:
    if isinstance(e, A.IntLit):
        return INT
    if isinstance(e, A.FloatLit):
        return FLOAT
    if isinstance(e, A.StrLit):
        return STR
    if isinstance(e, A.BoolLit):
        return BOOL
    if isinstance(e, A.UnitLit):
        return UNIT
    if isinstance(e, A.Name):
        return name(c, e)
    if isinstance(e, A.Hole):
        if c.ctx.mode != "body":
            c.err("V010", e.span, "holes are not allowed in contracts")
        c.err("V010", e.span, f"hole: expected `{c.show_ty(expected) if expected else 'unknown'}`",
              "replace `hole` with an expression of that type",
              expected=c.show_ty(expected) if expected else "?", in_scope=c.scope_summary())
        return expected or fresh()
    if isinstance(e, A.ListLit):
        elem: T = fresh("E")
        if expected is not None:
            r = c.sub.resolve(expected)
            if isinstance(r, Ty) and r.name == "List":
                elem = r.args[0]
        for it in e.items:
            c.coerce(it, c.infer(it, elem), elem, "list element")
        return Ty("List", (elem,))
    if isinstance(e, A.Call):
        return call(c, e, expected)
    if isinstance(e, A.Field):
        return field(c, e)
    if isinstance(e, A.Index):
        ot = c.infer(e.obj, None)
        it = c.infer(e.index, INT)
        c.coerce(e.index, it, INT, "index")
        ro = c.base_of(ot)
        if isinstance(ro, Ty) and ro.name == "List":
            c.oblige("index", e, e.span, f"index `{show(e.index)}` is within `0 <= i < len({show(e.obj)})`")
            return ro.args[0]
        if isinstance(ro, Ty) and ro.name == "Str":
            c.oblige("index", e, e.span, f"index `{show(e.index)}` is within `0 <= i < len({show(e.obj)})`")
            return STR
        if isinstance(ro, Ty) and ro.name == "Map":
            c.err("V017", e.span, "maps are not indexed with `[]`", "use `get(m, key)`, which returns an Option")
            return ro.args[1]
        c.err("V003", e.span, f"cannot index a value of type `{c.show_ty(ot)}`")
        return fresh()
    if isinstance(e, A.Unary):
        t = c.infer(e.operand, None)
        if e.op == "!":
            c.coerce(e.operand, t, BOOL, "operand of `!`")
            return BOOL
        return c.arith("-", e.operand, t, t, e.span)
    if isinstance(e, A.Binary):
        return binary(c, e)
    if isinstance(e, A.Try):
        return try_(c, e)
    if isinstance(e, A.IfExpr):
        c.expect_bool(e.cond, "`if` condition")
        tt = c.infer_block(e.then, expected)
        if e.else_ is None:
            r = c.sub.resolve(tt)
            if expected is not None and c.base_of(expected) != UNIT and c.ctx.mode == "body" \
                    and not (isinstance(r, Ty) and r.name in ("Unit", "Never")):
                c.err("V014", e.span, "`if` without `else` has no value when the condition is false",
                      "add an `else` branch")
            return UNIT
        et = c.infer(e.else_, expected) if isinstance(e.else_, A.IfExpr) else c.infer_block(e.else_, expected)
        return join(c, tt, et, e.span, "`if` branches")
    if isinstance(e, A.MatchExpr):
        return match(c, e, expected)
    if isinstance(e, A.BlockExpr):
        return c.infer_block(e.block, expected)
    if isinstance(e, A.StructLit):
        return struct_lit(c, e)
    if isinstance(e, A.Lambda):
        from .infer_fn import lambda_
        return lambda_(c, e)
    if isinstance(e, A.Quant):
        dt = c.infer(e.domain, None)
        el = fresh("E")
        if not c.unify(dt, Ty("List", (el,))):
            c.err("V003", e.domain.span, f"`{e.kind}` ranges over a List (e.g. `range(0, n)`), found "
                  f"`{c.show_ty(dt)}`")
        c.push()
        c.bind(e.var, el, False, e.span)
        c.expect_bool(e.body, f"`{e.kind}` body")
        c.pop()
        return BOOL
    c.err("V017", e.span, f"unsupported expression `{type(e).__name__}`")
    return fresh()


def join(c: "Checker", a: T, b: T, span: A.Span, what: str) -> T:
    ra, rb = c.sub.resolve(a), c.sub.resolve(b)
    if isinstance(ra, Ty) and ra.name == "Never":
        return b
    if isinstance(rb, Ty) and rb.name == "Never":
        return a
    if not c.unify(a, b):
        c.err("V003", span, f"{what} have different types: `{c.show_ty(a)}` and `{c.show_ty(b)}`")
        return a
    # refinements join to their base
    if str(c.sub.resolve(a)) != str(c.sub.resolve(b)):
        return c.base_of(a)
    return a


def name(c: "Checker", e: A.Name) -> T:
    v = c.lookup_use(e.id, e.span)
    if v is not None:
        return v.ty
    if e.id in c.consts:
        return c.resolve_ref(c.consts[e.id].type)
    if e.id == "None":
        c.calls[id(e)] = "None"
        return Ty("Option", (fresh(),))
    if e.id == "result":
        c.err("V002", e.span, "`result` is only defined inside `ensures`")
        return fresh()
    if e.id in c.fns:
        from .infer_fn import fn_ref
        return fn_ref(c, e)
    if builtin_overloads(e.id) is not None:
        c.err("V017", e.span, f"`{e.id}` is a builtin; builtins cannot be passed as values",
              f"wrap it: `fn(x: Int) -> Int {{ {e.id}(x) }}`")
        return fresh()
    if e.id in c.enums:
        c.err("V003", e.span, f"`{e.id}` is an enum type, not a value", f"pick a variant: `{e.id}.Variant`")
        return fresh()
    pool = list(c.scope_summary()) + list(c.consts)
    c.err("V002", e.span, f"unknown name `{e.id}`", c.suggest(e.id, pool))
    return fresh()


def effect_check(c: "Checker", effects: tuple[str, ...] | list[str], span: A.Span, callee: str) -> None:
    missing = [x for x in effects if x not in c.ctx.effects]
    if not missing:
        return
    if c.ctx.mode in ("contract", "example", "pred", "const"):
        c.err("V013", span, f"`{callee}` has effects {missing} and cannot be used in a contract")
    else:
        owner = c.ctx.fn.name if c.ctx.fn else "this code"
        c.err("V006", span, f"`{callee}` performs effect(s) {missing}, but `{owner}` does not declare them",
              f"add `effects [{', '.join(sorted(set(missing) | c.ctx.effects))}]` to `{owner}`")


def call(c: "Checker", e: A.Call, expected: Optional[T]) -> T:
    f = e.func
    if isinstance(f, A.Field) and isinstance(f.obj, A.Name) and f.obj.id in c.enums \
            and c.lookup(f.obj.id) is None:
        return variant(c, e, f.obj.id, f.name, e.args)
    if not isinstance(f, A.Name):
        c.err("V017", e.span, "only named functions can be called", "Vow has no methods: write `f(x)`, "
              "not `x.f()`")
        for a in e.args:
            c.infer(a, None)
        return fresh()
    fname = f.id
    if fname in ("Some", "Ok", "Err"):
        c.calls[id(e)] = fname
        if len(e.args) != 1:
            c.err("V004", e.span, f"`{fname}` takes exactly one argument")
            return fresh()
        exp = c.sub.resolve(expected) if expected is not None else None
        if fname == "Some":
            inner = exp.args[0] if isinstance(exp, Ty) and exp.name == "Option" else fresh()
            c.coerce(e.args[0], c.infer(e.args[0], inner), inner, "argument of `Some`")
            return Ty("Option", (inner,))
        ok_t, err_t = (exp.args if isinstance(exp, Ty) and exp.name == "Result" else (fresh(), fresh()))
        target = ok_t if fname == "Ok" else err_t
        c.coerce(e.args[0], c.infer(e.args[0], target), target, f"argument of `{fname}`")
        return Ty("Result", (ok_t, err_t))
    if fname in c.refinements or fname == "Nat":
        c.calls[id(e)] = "refine"
        if len(e.args) != 1:
            c.err("V004", e.span, f"`{fname}(...)` takes exactly one value")
            return Ty(fname)
        base = c.base_of(Ty(fname))
        c.coerce(e.args[0], c.infer(e.args[0], base), base, f"argument of `{fname}`")
        c.oblige("refine", e, e.span, f"`{show(e.args[0])}` satisfies `{fname}`", Ty(fname))
        return Ty(fname)
    if fname in c.structs:
        c.err("V017", e.span, f"structs are built with braces", f"write `{fname} {{ field: value, ... }}`")
        return Ty(fname)
    var = c.lookup_use(fname, f.span)
    if var is not None:
        from .infer_fn import value_call
        c.types[id(f)] = var.ty
        return value_call(c, e, var.ty)
    if fname in c.fns:
        return user_call(c, e, c.fns[fname], expected)
    overloads = builtin_overloads(fname)
    if overloads is not None:
        return builtin_call(c, e, fname, overloads, expected)
    pool = list(c.fns) + builtin_names()
    c.err("V002", e.span, f"unknown function `{fname}`", c.suggest(fname, pool))
    for a in e.args:
        c.infer(a, None)
    return fresh()


def user_call(c: "Checker", e: A.Call, fn: A.FnDecl, expected: Optional[T]) -> T:
    c.calls[id(e)] = "user"
    cur = c.ctx.fn
    if cur is not None:
        c.calls_graph.setdefault(cur.name, set()).add(fn.name)
        same_scc = fn.name in c.scc_of.get(cur.name, frozenset())
        if same_scc and c.ctx.mode == "body":
            c.recursive.add(fn.name)
            c.recursive.add(cur.name)
            if fn.name == cur.name and fn.decreases is None and not fn.partial:
                c.err("V009", e.span, f"recursive call to `{fn.name}` but it has no `decreases` measure",
                      "add `decreases <non-negative Int that shrinks on each call>` to the function, "
                      "or mark it `partial`")
            elif fn.decreases is not None and cur.decreases is not None:
                c.oblige("decreases", e, e.span, f"measure `{show(fn.decreases)}` of `{fn.name}` is below "
                         f"`{show(cur.decreases)}` of `{cur.name}` at this call")
    if c.ctx.mode in ("contract", "example", "pred") and fn.effects:
        c.err("V013", e.span, f"`{fn.name}` has effects and cannot be used in a contract")
    else:
        effect_check(c, fn.effects, e.span, fn.name)
    if len(e.args) != len(fn.params):
        c.err("V004", e.span, f"`{fn.name}` takes {len(fn.params)} argument(s), got {len(e.args)}",
              f"signature: {fn.name}({', '.join(f'{p.name}: {p.type}' for p in fn.params)})")
    from .infer_fn import instantiate, type_env
    with type_env(c, instantiate(c, fn)):
        ptys = [c.resolve_ref(p.type) for p in fn.params]
        ret = c.resolve_ref(fn.ret)
    if expected is not None and fn.tparams:
        c.unify(ret, expected)      # lets `let x: List[Int] = empty[Int]()`-style uses pick the type
    for a, p, pt in zip(e.args, fn.params, ptys):
        c.coerce(a, c.infer(a, pt), pt, f"argument `{p.name}` of `{fn.name}`")
    for a in e.args[len(fn.params):]:
        c.infer(a, None)
    for r in fn.requires:
        c.oblige("requires", e, e.span, f"precondition of `{fn.name}`: `{show(r)}`").node = e
    return ret


def builtin_call(c: "Checker", e: A.Call, fname: str, overloads, expected: Optional[T]) -> T:
    c.calls[id(e)] = "builtin"
    arg_types = [c.infer(a, None) for a in e.args]
    for ov in overloads:
        if len(ov.params) != len(arg_types):
            continue
        trial = Subst(dict(c.sub.m))
        if all(trial.unify(a, p, c.base_of) for a, p in zip(arg_types, ov.params)):
            if expected is not None:
                trial.unify(ov.ret, expected, c.base_of)
            c.sub = trial
            for a, at, p in zip(e.args, arg_types, ov.params):
                c.coerce(a, at, p, f"argument of `{fname}`")
            effect_check(c, ov.effects, e.span, fname)
            if ov.requires:
                c.oblige("builtin", e, e.span, f"precondition of `{fname}`: {ov.requires}")
            if fname in ("is_sorted", "sorted", "min_of", "max_of"):
                el = c.sub.resolve(arg_types[0])
                el = el.args[0] if isinstance(el, Ty) and el.args else el
                if isinstance(el, Ty) and c.base_of(el).name not in ("Int", "Float", "Str"):
                    c.err("V003", e.span, f"`{fname}` needs a list of Int, Float or Str")
            return ov.ret
    sigs = "; ".join(f"{fname}({', '.join(str(p) for p in ov.params)}) -> {ov.ret}" for ov in overloads)
    c.err("V003" if any(len(o.params) == len(arg_types) for o in overloads) else "V004", e.span,
          f"no version of `{fname}` takes ({', '.join(c.show_ty(t) for t in arg_types)})",
          f"available: {sigs}")
    return overloads[0].ret


def variant(c: "Checker", e: Optional[A.Call], enum: str, vname: str, args: list[A.Expr]) -> T:
    ed = c.enums[enum]
    v = next((v for v in ed.variants if v.name == vname), None)
    if v is None:
        c.err("V002", (e.span if e else ed.span), f"`{enum}` has no variant `{vname}`",
              c.suggest(vname, [x.name for x in ed.variants]))
        return Ty(enum)
    if e is not None:
        c.calls[id(e)] = "variant"
    if len(args) != len(v.fields):
        span = e.span if e else ed.span
        c.err("V004", span, f"`{enum}.{vname}` takes {len(v.fields)} value(s), got {len(args)}")
    for a, f in zip(args, v.fields):
        ft = c.resolve_ref(f.type)
        c.coerce(a, c.infer(a, ft), ft, f"field `{f.name}` of `{enum}.{vname}`")
    return Ty(enum)


def field(c: "Checker", e: A.Field) -> T:
    if isinstance(e.obj, A.Name) and e.obj.id in c.enums and c.lookup(e.obj.id) is None:
        ed = c.enums[e.obj.id]
        v = next((v for v in ed.variants if v.name == e.name), None)
        if v is not None and v.fields:
            c.err("V004", e.span, f"`{e.obj.id}.{e.name}` needs its fields",
                  f"write `{e.obj.id}.{e.name}({', '.join(f.name for f in v.fields)})`")
        return variant(c, None, e.obj.id, e.name, []) if v is None or not v.fields else Ty(e.obj.id)
    ot = c.sub.resolve(c.infer(e.obj, None))
    if isinstance(ot, Ty) and ot.name in c.structs:
        sd = c.structs[ot.name]
        f = next((f for f in sd.fields if f.name == e.name), None)
        if f is None:
            c.err("V002", e.span, f"`{ot.name}` has no field `{e.name}`",
                  c.suggest(e.name, [f.name for f in sd.fields]))
            return fresh()
        return c.resolve_ref(f.type)
    c.err("V003", e.span, f"`{c.show_ty(ot)}` has no fields", "Vow has no methods: call functions as `f(x)`")
    return fresh()


def binary(c: "Checker", e: A.Binary) -> T:
    op = e.op
    if op in ("&&", "||", "==>"):
        c.expect_bool(e.left, f"left side of `{op}`")
        c.expect_bool(e.right, f"right side of `{op}`")
        return BOOL
    lt = c.infer(e.left, None)
    rt = c.infer(e.right, lt)
    if op in COMPARE:
        if isinstance(c.sub.resolve(lt), Ty) and c.sub.resolve(lt).name == "Fn":
            c.err("V003", e.span, "function values cannot be compared")
            return BOOL
        if not c.unify(lt, rt):
            c.err("V003", e.span, f"cannot compare `{c.show_ty(lt)}` with `{c.show_ty(rt)}`",
                  c.conversion_hint(rt, lt))
        elif op not in ("==", "!="):
            b = c.base_of(lt)
            if isinstance(b, Ty) and b.name not in ("Int", "Float", "Str"):
                c.err("V003", e.span, f"`{op}` orders Int, Float or Str values, not `{b}`")
        return BOOL
    if op == "++":
        b = c.base_of(lt)
        if not c.unify(lt, rt) or not (isinstance(b, Ty) and b.name in ("Str", "List")):
            c.err("V003", e.span, f"`++` joins two Str or two List values, found `{c.show_ty(lt)}` and "
                  f"`{c.show_ty(rt)}`", "convert numbers with `to_str(x)`")
        return b
    t = c.arith(op, e, lt, rt, e.span)
    if op in ("/", "%"):
        if op == "%" and t == FLOAT:
            c.err("V003", e.span, "`%` works on Int only")
        if not (isinstance(e.right, (A.IntLit, A.FloatLit)) and e.right.value != 0):
            c.oblige("div", e, e.span, f"divisor `{show(e.right)}` is not zero")
    return t


def try_(c: "Checker", e: A.Try) -> T:
    t = c.sub.resolve(c.infer(e.expr, None))
    from .infer_fn import in_lambda_error
    if in_lambda_error(c, "?", e.span):
        return fresh()
    fn = c.ctx.fn
    if fn is None or c.ctx.mode != "body":
        c.err("V012", e.span, "`?` is only allowed in a function body")
        return fresh()
    ret = c.sub.resolve(c.resolve_ref(fn.ret))
    if isinstance(t, Ty) and t.name == "Result":
        if not (isinstance(ret, Ty) and ret.name == "Result"):
            c.err("V012", e.span, f"`?` on a Result needs `{fn.name}` to return a Result",
                  "match on the value instead")
        elif not c.unify(t.args[1], ret.args[1]):
            c.err("V012", e.span, f"error types differ: `{c.show_ty(t.args[1])}` vs "
                  f"`{c.show_ty(ret.args[1])}`", "map the error with a `match`")
        return t.args[0]
    if isinstance(t, Ty) and t.name == "Option":
        if not (isinstance(ret, Ty) and ret.name == "Option"):
            c.err("V012", e.span, f"`?` on an Option needs `{fn.name}` to return an Option")
        return t.args[0]
    c.err("V012", e.span, f"`?` needs a Result or Option, found `{c.show_ty(t)}`")
    return fresh()


def struct_lit(c: "Checker", e: A.StructLit) -> T:
    sd = c.structs.get(e.name)
    if sd is None:
        c.err("V002", e.span, f"unknown struct `{e.name}`", c.suggest(e.name, c.structs))
        for _, v in e.fields:
            c.infer(v, None)
        return fresh()
    given = {}
    for fname, v in e.fields:
        f = next((f for f in sd.fields if f.name == fname), None)
        if f is None:
            c.err("V002", v.span, f"`{e.name}` has no field `{fname}`",
                  c.suggest(fname, [f.name for f in sd.fields]))
            c.infer(v, None)
            continue
        if fname in given:
            c.err("V011", v.span, f"field `{fname}` given twice")
        given[fname] = v
        ft = c.resolve_ref(f.type)
        c.coerce(v, c.infer(v, ft), ft, f"field `{fname}`")
    missing = [f.name for f in sd.fields if f.name not in given]
    if missing:
        c.err("V004", e.span, f"missing field(s) {missing} for `{e.name}`",
              "every field must be given; there are no defaults")
    if sd.invariants:
        for inv in sd.invariants:
            c.oblige("struct-inv", e, e.span, f"invariant of `{e.name}`: `{show(inv)}`")
    return Ty(e.name)


def ctor_table(c: "Checker"):
    def table(t: T):
        t = c.sub.resolve(t)
        if isinstance(t, TVar):
            return None
        b = c.base_of(t)
        if b.name == "Bool":
            return exhaust.bool_ctors()
        if b.name == "Option":
            return [("Some", [b.args[0]]), ("None", [])]
        if b.name == "Result":
            return [("Ok", [b.args[0]]), ("Err", [b.args[1]])]
        if b.name in c.enums:
            ed = c.enums[b.name]
            return [(f"{ed.name}.{v.name}", [c.resolve_ref(f.type) for f in v.fields]) for v in ed.variants]
        return None
    return table


def bind_pattern(c: "Checker", p: A.Pattern, t: T) -> None:
    rt = c.sub.resolve(t)
    if p.kind == "wild":
        return
    if p.kind == "bind":
        c.bind(p.name, t, False, p.span)
        return
    if p.kind == "lit":
        lt = c.infer(p.lit, t)  # type: ignore[arg-type]
        if not c.unify(lt, t):
            c.err("V003", p.span, f"pattern of type `{c.show_ty(lt)}` cannot match `{c.show_ty(t)}`")
        return
    b = c.base_of(rt)
    name_ = p.name
    if name_ in ("Some", "None"):
        inner = fresh()
        if not c.unify(t, Ty("Option", (inner,))):
            c.err("V003", p.span, f"`{name_}` matches an Option, but the value is `{c.show_ty(t)}`")
        fields = [inner] if name_ == "Some" else []
    elif name_ in ("Ok", "Err"):
        ok_t, err_t = fresh(), fresh()
        if not c.unify(t, Ty("Result", (ok_t, err_t))):
            c.err("V003", p.span, f"`{name_}` matches a Result, but the value is `{c.show_ty(t)}`")
        fields = [ok_t] if name_ == "Ok" else [err_t]
    elif "." in name_:
        enum, vname = name_.split(".", 1)
        if enum not in c.enums:
            c.err("V002", p.span, f"unknown enum `{enum}`", c.suggest(enum, c.enums))
            return
        if not c.unify(t, Ty(enum)):
            c.err("V003", p.span, f"`{name_}` matches `{enum}`, but the value is `{c.show_ty(t)}`")
        v = next((v for v in c.enums[enum].variants if v.name == vname), None)
        if v is None:
            c.err("V002", p.span, f"`{enum}` has no variant `{vname}`",
                  c.suggest(vname, [x.name for x in c.enums[enum].variants]))
            return
        fields = [c.resolve_ref(f.type) for f in v.fields]
    else:
        owner = next((en for en, ed in c.enums.items() if any(v.name == name_ for v in ed.variants)), None)
        fix = f"write `{owner}.{name_}`" if owner else ""
        c.err("V002", p.span, f"unknown pattern `{name_}`", fix or "enum variants are written `Enum.Variant`")
        return
    if p.args and len(p.args) != len(fields):
        c.err("V004", p.span, f"`{name_}` has {len(fields)} field(s), pattern gives {len(p.args)}")
    for sub, ft in zip(p.args, fields):
        bind_pattern(c, sub, ft)


def match(c: "Checker", e: A.MatchExpr, expected: Optional[T]) -> T:
    st = c.infer(e.scrutinee, None)
    result: Optional[T] = None
    for arm in e.arms:
        c.push()
        bind_pattern(c, arm.pattern, st)
        bt = c.infer(arm.body, expected)
        c.pop()
        result = bt if result is None else join(c, result, bt, arm.span, "`match` arms")
    if not e.arms:
        c.err("V005", e.span, "`match` has no arms")
        return NEVER
    w = exhaust.witness([a.pattern for a in e.arms], c.sub.resolve(st), ctor_table(c))
    if w is not None:
        c.err("V005", e.span, f"`match` does not handle `{w}`",
              f"add an arm `{w} => ...` (or `_ => ...` as the last arm)", missing_case=w)
    return result if result is not None else UNIT
