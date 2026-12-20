"""Type checking for function values (0.2): generic instantiation, `fn(..) -> T { .. }` closures,
named functions passed as values, and calls through a value of type `fn(A) -> B`.

Function values are pure: a closure cannot perform effects, cannot `return`, `break` or use `?` past its
own body, and can only capture `let` bindings (values that never change), so it behaves the same
whenever it is called.
"""
from __future__ import annotations

from contextlib import contextmanager
from typing import TYPE_CHECKING, Optional

from . import syntax as A
from .vtypes import NEVER, UNIT, T, Ty, fresh

if TYPE_CHECKING:
    from .checker import Checker


@contextmanager
def type_env(c: "Checker", env: dict[str, T]):
    """Resolve type-parameter names through `env` while the block runs."""
    saved = c.tenv
    c.tenv = env
    try:
        yield
    finally:
        c.tenv = saved


def instantiate(c: "Checker", fn: A.FnDecl) -> dict[str, T]:
    """Fresh type variables for each type parameter of `fn`, for one use of it."""
    return {tp: fresh(tp) for tp in fn.tparams}


def fn_type(c: "Checker", fn: A.FnDecl) -> T:
    with type_env(c, instantiate(c, fn)):
        return Ty("Fn", tuple(c.resolve_ref(p.type) for p in fn.params) + (c.resolve_ref(fn.ret),))


def fn_ref(c: "Checker", e: A.Name) -> T:
    """A named function used as a value, e.g. `map(xs, double)`."""
    fn = c.fns[e.id]
    if fn.effects:
        c.err("V013", e.span, f"`{e.id}` has effects {fn.effects}; only pure functions can be passed as values",
              "call it directly instead")
    c.calls[id(e)] = "fnref"
    cur = c.ctx.fn
    if cur is not None:
        c.calls_graph.setdefault(cur.name, set()).add(fn.name)
        if fn.name in c.scc_of.get(cur.name, frozenset()):
            c.recursive.update((fn.name, cur.name))
            if fn.decreases is None and not fn.partial:
                c.err("V009", e.span, f"`{fn.name}` is passed as a value inside its own recursion cycle but has "
                      "no `decreases` measure", "add `decreases` to every function in the cycle, or mark "
                      "them `partial`")
    return fn_type(c, fn)


def value_call(c: "Checker", e: A.Call, ft: T) -> T:
    """`f(x)` where `f` is a variable holding a function value."""
    assert isinstance(e.func, A.Name)
    rt = c.sub.resolve(ft)
    if not (isinstance(rt, Ty) and rt.name == "Fn"):
        c.err("V017", e.span, f"`{e.func.id}` is a variable of type `{c.show_ty(ft)}`, not a function")
        for a in e.args:
            c.infer(a, None)
        return fresh()
    c.calls[id(e)] = "value"
    params, ret = rt.args[:-1], rt.args[-1]
    if len(e.args) != len(params):
        c.err("V004", e.span, f"`{e.func.id}` takes {len(params)} argument(s), got {len(e.args)}")
    for a, pt in zip(e.args, params):
        c.coerce(a, c.infer(a, pt), pt, f"argument of `{e.func.id}`")
    for a in e.args[len(params):]:
        c.infer(a, None)
    return ret


def lambda_(c: "Checker", e: A.Lambda) -> T:
    from .checker import Ctx
    saved_ctx, saved_floor, saved_loops = c.ctx, c.lambda_floor, c.loop_depth
    params = [(p, c.resolve_ref(p.type)) for p in e.params]
    ret = c.resolve_ref(e.ret)
    c.lambda_floor = len(c.scopes)
    c.captures[id(e)] = []
    c.lambda_stack.append(e)
    c.ctx = Ctx(saved_ctx.fn, "body", set(), saved_ctx.owner)
    c.loop_depth = 0
    c.push()
    try:
        for p, ty in params:
            c.bind(p.name, ty, False, p.span)
        body_ty = c.infer_block(e.body, ret)
        tail = e.body.tail
        rb = c.sub.resolve(body_ty)
        if isinstance(rb, Ty) and rb.name == "Never":
            pass
        elif tail is not None:
            c.coerce(tail, body_ty, ret, "value of the fn")
        elif c.base_of(ret) != UNIT:
            c.err("V014", e.span, f"this fn must produce `{c.show_ty(ret)}` but its body ends without a value",
                  "end the body with an expression")
    finally:
        c.pop()
        c.ctx, c.lambda_floor, c.loop_depth = saved_ctx, saved_floor, saved_loops
        c.lambda_stack.pop()
    return Ty("Fn", tuple(t for _, t in params) + (ret,))


def note_capture(c: "Checker", name: str, depth: int, mutable: bool, span: A.Span, assigning: bool) -> None:
    """Called on every variable lookup: records what closures capture and rejects capturing a `var`."""
    if not c.lambda_stack or depth >= c.lambda_floor:
        return
    if mutable:
        c.err("V008", span, f"a fn value cannot {'assign' if assigning else 'capture'} `{name}`, which is a `var`",
              f"copy it first: `let {name}_now = {name}`, and use that inside the fn")
    lam = c.lambda_stack[-1]
    caps = c.captures[id(lam)]
    if name not in caps:
        caps.append(name)
    for outer in c.lambda_stack[:-1]:      # nested closures: every enclosing closure captures it too
        if name not in c.captures[id(outer)]:
            c.captures[id(outer)].append(name)


def in_lambda_error(c: "Checker", what: str, span: A.Span) -> bool:
    if c.lambda_stack:
        c.err("V017", span, f"`{what}` is not allowed inside a fn value",
              "a fn value's last expression is its result" if what == "return" else
              "handle the Option or Result with `match` inside the fn")
        return True
    return False


def never() -> T:
    return NEVER


def check_tparams(c: "Checker", fn: A.FnDecl) -> dict[str, T]:
    env: dict[str, T] = {}
    for tp in fn.tparams:
        if tp in c.structs or tp in c.enums or tp in c.refinements or tp in ("Int", "Bool", "Str", "Float",
                                                                             "Unit", "Nat", "List", "Map",
                                                                             "Option", "Result", "Fn"):
            c.err("V011", fn.span, f"type parameter `{tp}` of `{fn.name}` has the name of a type",
                  "use a single capital letter such as `T`")
        if tp in env:
            c.err("V011", fn.span, f"type parameter `{tp}` is listed twice")
        env[tp] = Ty(tp)
    return env


def is_fn_type(t: Optional[T]) -> bool:
    return isinstance(t, Ty) and t.name == "Fn"
