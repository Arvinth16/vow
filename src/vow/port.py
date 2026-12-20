"""Vow contracts for existing Python code (`vow port FILE.py`).

    from vow.port import contract

    @contract(requires=["len(xs) > 0"],
              ensures=["min(xs) <= result <= max(xs)"],
              examples=["mean([2, 4]) == 3"])
    def mean(xs: list[int]) -> float:
        return sum(xs) / len(xs)

Contracts are Python expressions over the parameters (and `result` in `ensures`). At run time the decorator
checks them (set VOW_CHECKS=0 to turn checks off). `vow port FILE.py` property-tests every contracted function
with inputs generated from its type annotations, runs its examples, and mutation-audits it to find
contracts too weak to catch bugs. Python is not proved: use Vow for that.
"""
from __future__ import annotations

import functools
import inspect
import os
import types
import typing
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from .runtime import PreconditionError, VowContractError

CHECKS = os.environ.get("VOW_CHECKS", "1") != "0"


@dataclass
class Spec:
    name: str
    requires: list[str]
    ensures: list[str]
    examples: list[str]
    params: list[str]
    fn: Callable = field(repr=False, default=None)        # the undecorated function


def _compile(exprs, what: str, fn_name: str) -> list[tuple[str, Any]]:
    out = []
    for e in ([exprs] if isinstance(exprs, str) else list(exprs)):
        try:
            out.append((e, compile(e, f"<{what} of {fn_name}>", "eval")))
        except SyntaxError as err:
            raise SyntaxError(f"{what} of {fn_name} is not a Python expression: {e!r} ({err.msg})") from None
    return out


def contract(requires=(), ensures=(), examples=()) -> Callable:
    """Attach and enforce a contract. Each clause is a Python expression string."""
    def deco(fn: Callable) -> Callable:
        params = list(inspect.signature(fn).parameters)
        pre = _compile(requires, "requires", fn.__name__)
        post = _compile(ensures, "ensures", fn.__name__)
        _compile(examples, "example", fn.__name__)
        sig = inspect.signature(fn)

        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            if not CHECKS:
                return fn(*args, **kwargs)
            bound = sig.bind(*args, **kwargs)
            bound.apply_defaults()
            env = dict(bound.arguments)
            # One namespace, not globals + locals: generator expressions in a clause can't see eval locals.
            ns = {**fn.__globals__, **env}
            for text, code in pre:
                if not eval(code, ns):  # noqa: S307 - the module's own contract text
                    raise PreconditionError("requires", f"{fn.__name__}:requires",
                                            f"precondition of {fn.__name__} failed: {text}", dict(env))
            result = fn(*args, **kwargs)
            env["result"] = ns["result"] = result
            for text, code in post:
                if not eval(code, ns):  # noqa: S307
                    raise VowContractError("ensures", f"{fn.__name__}:ensures",
                                           f"{fn.__name__} broke its promise: {text}", dict(env))
            return result
        wrapper.__vow_port__ = Spec(fn.__name__, [t for t, _ in pre], [t for t, _ in post],  # type: ignore
                                    list([examples] if isinstance(examples, str) else examples), params, fn)
        return wrapper
    return deco


# ---------------------------------------------------------------- strategies from type annotations

class Unannotated(Exception):
    pass


def strategy_for(tp: Any):
    from hypothesis import strategies as st
    if tp is inspect.Parameter.empty or tp is Any:
        raise Unannotated("annotate every parameter (e.g. `xs: list[int]`) so inputs can be generated")
    origin, args = typing.get_origin(tp), typing.get_args(tp)
    if tp is int:
        return st.one_of(st.integers(-20, 20), st.integers(-1000, 1000))
    if tp is bool:
        return st.booleans()
    if tp is float:
        return st.floats(-1e6, 1e6, allow_nan=False, allow_infinity=False)
    if tp is str:
        return st.one_of(st.text(alphabet="abcxyz 019,.-AZ", max_size=8), st.text(max_size=6))
    if tp is type(None):
        return st.none()
    if origin in (list, typing.List) or tp is list:
        return st.lists(strategy_for(args[0] if args else int), max_size=10)
    if origin in (tuple, typing.Tuple):
        if len(args) == 2 and args[1] is Ellipsis:
            return st.lists(strategy_for(args[0]), max_size=10).map(tuple)
        return st.tuples(*[strategy_for(a) for a in args])
    if origin in (dict, typing.Dict):
        return st.dictionaries(strategy_for(args[0]), strategy_for(args[1]), max_size=5)
    if origin in (set, frozenset):
        return st.frozensets(strategy_for(args[0]), max_size=8).map(origin)
    if origin is typing.Union or origin is types.UnionType:
        return st.one_of(*[strategy_for(a) for a in args])
    if origin is typing.Literal:
        return st.sampled_from(args)
    if isinstance(tp, type) and hasattr(tp, "__dataclass_fields__"):
        hints = typing.get_type_hints(tp)
        return st.builds(tp, **{k: strategy_for(v) for k, v in hints.items()})
    raise Unannotated(f"no input generator for type {tp!r}; use int, float, str, bool, list, tuple, dict, "
                      "set, Optional, Literal or a dataclass of those")


# ---------------------------------------------------------------- testing one function

@dataclass
class PortReport:
    fn: str
    status: str = "pass"              # pass | fail | skip
    valid_inputs: int = 0
    failure: Optional[dict] = None
    reason: str = ""
    examples_run: int = 0
    example_failures: list = field(default_factory=list)


def run_examples(spec: Spec, module_globals: dict, wrapped: Callable) -> tuple[int, list]:
    env = dict(module_globals)
    env[spec.name] = wrapped
    fails = []
    for ex in spec.examples:
        try:
            ok = eval(ex, env)  # noqa: S307 - the module's own example text
            if not ok:
                fails.append({"example": ex, "error": "evaluated to False"})
        except Exception as e:  # noqa: BLE001
            fails.append({"example": ex, "error": f"{type(e).__name__}: {e}"})
    return len(spec.examples), fails


def test_spec(spec: Spec, wrapped: Callable, module_globals: dict, max_examples: int = 200,
              timeout_s: float = 20.0) -> PortReport:
    from hypothesis import HealthCheck, Phase, given, settings
    from hypothesis import strategies as st
    from hypothesis.errors import Unsatisfiable
    from .proptest import _Timeout, time_limit, vshow
    rep = PortReport(spec.name)
    rep.examples_run, rep.example_failures = run_examples(spec, module_globals, wrapped)
    try:
        hints = typing.get_type_hints(spec.fn)
        sig = inspect.signature(spec.fn)
        strats = {p: strategy_for(hints.get(p, sig.parameters[p].annotation)) for p in spec.params}
    except (Unannotated, NameError) as e:
        rep.status, rep.reason = "skip", str(e)
        return rep
    counter = {"valid": 0}
    failure: dict = {}

    def body(**kw):
        counter["last"] = dict(kw)       # Hypothesis replays the shrunk failing input last
        try:
            wrapped(**kw)
        except PreconditionError as e:
            if e.obligation == f"{spec.name}:requires":
                from hypothesis import assume
                assume(False)
            raise
        counter["valid"] += 1

    test = settings(max_examples=max_examples, deadline=None, database=None, derandomize=True,
                    phases=[Phase.generate, Phase.shrink],
                    suppress_health_check=list(HealthCheck))(given(**strats)(body))
    try:
        with time_limit(timeout_s):
            test()
    except _Timeout:
        rep.status, rep.reason = "skip", f"timed out after {timeout_s}s"
    except Unsatisfiable:
        rep.status, rep.reason = "skip", "no generated input satisfies `requires`"
    except BaseException as e:  # noqa: BLE001 - the shrunk failing input
        from hypothesis.errors import Flaky
        if isinstance(e, KeyboardInterrupt):
            raise
        if isinstance(e, Flaky):
            rep.status = "skip"
            rep.reason = f"property-test run was unstable ({type(e).__name__}): the function may not be deterministic"
            rep.valid_inputs = counter["valid"]
            return rep
        msg = str(e).split("\n")[0][:300]
        if isinstance(e, VowContractError) and msg.startswith(f"[{e.obligation}] {e.kind}: "):
            msg = msg[len(e.obligation) + len(e.kind) + 5:]
        failure = {"kind": getattr(e, "kind", type(e).__name__), "message": msg,
                   "input": {k: vshow(v) for k, v in counter.get("last", {}).items()}}
        rep.status, rep.failure = "fail", failure
    rep.valid_inputs = counter["valid"]
    if rep.example_failures and rep.status != "fail":
        rep.status = "fail"
    if rep.status == "pass" and rep.valid_inputs == 0 and spec.params:
        rep.status, rep.reason = "skip", "no generated input satisfies `requires`"
    del st
    return rep
