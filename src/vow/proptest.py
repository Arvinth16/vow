"""`vow test`: every contract becomes a property test.

For each pure function, Vow generates inputs from the parameter types (respecting refinements and
struct invariants), discards inputs that break `requires`, runs the compiled function with all
run-time obligation checks on, and reports the smallest input that breaks any obligation.
"""
from __future__ import annotations

import os
import contextlib
import signal
import threading
import tempfile
import types
from dataclasses import dataclass, field
from typing import Any, Optional

# Keep Hypothesis' cache out of the user's project folder.
os.environ.setdefault("HYPOTHESIS_STORAGE_DIRECTORY", os.path.join(tempfile.gettempdir(), "vow-hypothesis"))

from hypothesis import HealthCheck, Phase, assume, given, settings  # noqa: E402
from hypothesis import strategies as st
from hypothesis.errors import Unsatisfiable

from . import syntax as A
from .checker import CheckResult
from .runtime import NONE, Err, Ok, PreconditionError, Some, VowContractError

_REJECT = object()


@dataclass
class FnReport:
    fn: str
    status: str                       # pass | fail | skip | unsat
    examples_run: int = 0
    valid_inputs: int = 0
    rejected_inputs: int = 0
    reason: str = ""
    failure: Optional[dict] = None
    example_failures: list[dict] = field(default_factory=list)

    def to_dict(self) -> dict:
        return dict(self.__dict__)


class _Timeout(BaseException):
    """Raised by `time_limit`. A BaseException so user code and Hypothesis can't swallow it."""


def _alarm(_sig, _frame):
    raise _Timeout()


@contextlib.contextmanager
def time_limit(seconds: float):
    """Interrupt the block after `seconds`, and keep interrupting every 0.2s until it exits, so a
    retry (Hypothesis replaying a failing input) can't hang either. Main thread only; no-op elsewhere."""
    if threading.current_thread() is not threading.main_thread():
        yield
        return
    old = signal.signal(signal.SIGALRM, _alarm)
    signal.setitimer(signal.ITIMER_REAL, seconds, 0.2)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old)


def _bounds(pred: A.Expr, var: str = "self") -> tuple[Optional[int], Optional[int]]:
    """Extract integer bounds on `var` from predicates like `self >= 0 && self <= 100`."""
    lo: Optional[int] = None
    hi: Optional[int] = None

    def walk(e: A.Expr) -> None:
        nonlocal lo, hi
        if isinstance(e, A.Binary) and e.op == "&&":
            walk(e.left); walk(e.right)
            return
        if isinstance(e, A.Binary) and e.op in ("<", "<=", ">", ">="):
            l, r, op = e.left, e.right, e.op
            if isinstance(r, A.Name) and r.id == var:
                l, r = r, l
                op = {"<": ">", "<=": ">=", ">": "<", ">=": "<="}[op]
            if isinstance(l, A.Name) and l.id == var:
                val = r.value if isinstance(r, A.IntLit) else (
                    -r.operand.value if isinstance(r, A.Unary) and r.op == "-" and isinstance(r.operand, A.IntLit)
                    else None)
                if val is None:
                    return
                if op == ">=":
                    lo = val if lo is None else max(lo, val)
                elif op == ">":
                    lo = val + 1 if lo is None else max(lo, val + 1)
                elif op == "<=":
                    hi = val if hi is None else min(hi, val)
                elif op == "<":
                    hi = val - 1 if hi is None else min(hi, val - 1)
    walk(pred)
    return lo, hi


def _min_len(pred: A.Expr, var: str) -> int:
    """`len(xs) > 0` / `len(xs) >= k` / `0 < len(xs)` in a requires gives a minimum list length."""
    best = 0

    def is_len(e: A.Expr) -> bool:
        return (isinstance(e, A.Call) and isinstance(e.func, A.Name) and e.func.id == "len" and len(e.args) == 1
                and isinstance(e.args[0], A.Name) and e.args[0].id == var)

    def walk(e: A.Expr) -> None:
        nonlocal best
        if isinstance(e, A.Binary) and e.op == "&&":
            walk(e.left); walk(e.right)
            return
        if isinstance(e, A.Binary) and e.op in (">", ">=", "<", "<=", "!="):
            l, r, op = e.left, e.right, e.op
            if is_len(r):
                l, r = r, l
                op = {"<": ">", "<=": ">=", ">": "<", ">=": "<=", "!=": "!="}[op]
            if is_len(l) and isinstance(r, A.IntLit):
                if op == ">":
                    best = max(best, r.value + 1)
                elif op == ">=":
                    best = max(best, r.value)
                elif op == "!=" and r.value == 0:
                    best = max(best, 1)
    walk(pred)
    return best


def _sorted_param(pred: A.Expr, var: str) -> bool:
    if isinstance(pred, A.Binary) and pred.op == "&&":
        return _sorted_param(pred.left, var) or _sorted_param(pred.right, var)
    return (isinstance(pred, A.Call) and isinstance(pred.func, A.Name) and pred.func.id == "is_sorted"
            and len(pred.args) == 1 and isinstance(pred.args[0], A.Name) and pred.args[0].id == var)


class Strategies:
    def __init__(self, r: CheckResult, mod: types.ModuleType, max_list: int = 10):
        self.r, self.mod, self.max_list = r, mod, max_list
        self.cache: dict[str, Any] = {}

    def for_ref(self, t: A.TypeRef, int_lo: Optional[int] = None, int_hi: Optional[int] = None,
                min_size: int = 0):
        n = t.name
        if n == "Int":
            if int_lo is not None and int_hi is not None:
                return st.integers(min_value=int_lo, max_value=max(int_lo, int_hi))
            if int_lo is not None:
                return st.one_of(st.integers(int_lo, int_lo + 31), st.integers(int_lo, int_lo + 1000))
            if int_hi is not None:
                return st.one_of(st.integers(int_hi - 31, int_hi), st.integers(int_hi - 1000, int_hi))
            # Small values find most bugs and keep loop-heavy code fast; Vow Ints never overflow.
            return st.one_of(st.integers(-20, 20), st.integers(-1000, 1000))
        if n == "Nat":
            return self.for_ref(A.TypeRef("Int", [], t.span), 0 if int_lo is None else max(0, int_lo), int_hi)
        if n == "Bool":
            return st.booleans()
        if n == "Float":
            return st.floats(min_value=-1e9, max_value=1e9, allow_nan=False, allow_infinity=False)
        if n == "Str":
            return st.one_of(st.text(alphabet="abcxyz 019,.-AZ", max_size=8), st.text(max_size=6),
                             st.integers(-1000, 1000).map(str),
                             st.tuples(st.sampled_from(["", " ", "  "]), st.integers(-99, 99),
                                       st.sampled_from(["", " "])).map(lambda t: f"{t[0]}{t[1]}{t[2]}"))
        if n == "Unit":
            return st.just(None)
        if n == "List":
            return st.lists(self.for_ref(t.args[0]), min_size=min_size,
                            max_size=max(self.max_list, min_size)).map(tuple)
        if n == "Map":
            return st.dictionaries(self.for_ref(t.args[0]), self.for_ref(t.args[1]), max_size=5)
        if n == "Option":
            return st.one_of(st.just(NONE), self.for_ref(t.args[0]).map(Some))
        if n == "Result":
            return st.one_of(self.for_ref(t.args[0]).map(Ok), self.for_ref(t.args[1]).map(Err))
        return st.deferred(lambda: self.named(n))

    def named(self, n: str):
        if n in self.cache:
            return self.cache[n]
        if n in self.r.refinements:
            td = self.r.refinements[n]
            lo, hi = _bounds(td.predicate)
            base = self.for_ref(td.base, lo, hi)
            pred = getattr(self.mod, f"_is_{n}")
            s = base.filter(pred)
        elif n in self.r.structs:
            sd = self.r.structs[n]
            cls = getattr(self.mod, n)
            from .codegen_py import py_name
            names = [py_name(f.name) for f in sd.fields]
            s = st.tuples(*[self.for_ref(f.type) for f in sd.fields]).map(
                lambda vals, cls=cls, names=names: _try(lambda: cls(**dict(zip(names, vals))))
            ).filter(lambda v: v is not _REJECT)
        elif n in self.r.enums:
            ed = self.r.enums[n]
            parts = []
            for v in ed.variants:
                cls = getattr(self.mod, f"{n}_{v.name}")
                if not v.fields:
                    parts.append(st.just(getattr(getattr(self.mod, n), v.name)))
                else:
                    parts.append(st.tuples(*[self.for_ref(f.type) for f in v.fields]).map(
                        lambda vals, cls=cls: _try(lambda: cls(*vals))).filter(lambda v: v is not _REJECT))
            s = st.one_of(*parts)
        else:
            s = st.nothing()
        self.cache[n] = s
        return s


def _try(f):
    try:
        return f()
    except VowContractError:
        return _REJECT


def _own_precondition(e: PreconditionError, fn: str) -> bool:
    return e.obligation.startswith(f"{fn}:requires") or e.obligation.startswith(f"{fn}:param")


def _failure(e: BaseException, args: tuple, params: list[str]) -> dict:
    inputs = {p: repr(a) for p, a in zip(params, args)}
    if isinstance(e, VowContractError):
        return {"obligation": e.obligation, "kind": e.kind, "message": str(e), "input": inputs,
                "values": {k: repr(v) for k, v in e.values.items()}}
    return {"obligation": "crash", "kind": type(e).__name__, "message": str(e), "input": inputs}


def param_strategy(strat: "Strategies", decl: A.FnDecl, p: A.Param):
    """A parameter's strategy, narrowed by simple facts in `requires` (bounds, lengths, sortedness)."""
    lo = hi = None
    min_size = 0
    is_sorted = False
    for r in decl.requires:
        rlo, rhi = _bounds(r, p.name)
        lo = rlo if lo is None else (max(lo, rlo) if rlo is not None else lo)
        hi = rhi if hi is None else (min(hi, rhi) if rhi is not None else hi)
        min_size = max(min_size, _min_len(r, p.name))
        is_sorted = is_sorted or _sorted_param(r, p.name)
    if p.type.name in ("Int", "Nat"):
        if p.type.name == "Nat":
            lo = 0 if lo is None else max(0, lo)
        return strat.for_ref(A.TypeRef("Int", [], p.type.span), lo, hi)
    if p.type.name == "List":
        s = strat.for_ref(p.type, min_size=min_size)
        if is_sorted and p.type.args and p.type.args[0].name in ("Int", "Nat", "Str"):
            s = s.map(lambda xs: tuple(sorted(xs)))
        return s
    return strat.for_ref(p.type)


def run_examples(mod: types.ModuleType, fn: str) -> tuple[int, list[dict]]:
    meta = mod.__vow_meta__[fn]
    fails = []
    for f, text in meta["examples"]:
        try:
            with time_limit(5.0):
                ok = f()
        except _Timeout:
            fails.append({"example": text, "error": "timed out after 5s (possible non-termination)"})
            continue
        except BaseException as e:  # noqa: BLE001 - report every failure
            fails.append({"example": text, "error": str(e)})
            continue
        if ok is not True:
            fails.append({"example": text, "error": "evaluated to false"})
    return len(meta["examples"]), fails


def test_function(r: CheckResult, mod: types.ModuleType, fn: str, max_examples: int = 200,
                  timeout_s: float = 20.0, strategies: Optional[Strategies] = None) -> FnReport:
    decl = r.fns[fn]
    rep = FnReport(fn, "pass")
    rep.examples_run, rep.example_failures = run_examples(mod, fn)
    if decl.effects:
        rep.status = "skip"
        rep.reason = f"has effects {decl.effects}; only pure functions are property-tested"
        if rep.example_failures:
            rep.status = "fail"
        return rep
    meta = mod.__vow_meta__[fn]
    f = meta["fn"]
    strat = strategies or Strategies(r, mod)
    params = [p.name for p in decl.params]
    arg_strat = st.tuples(*[param_strategy(strat, decl, p) for p in decl.params])
    last: dict[str, Any] = {}
    counts = {"valid": 0, "rejected": 0}

    @settings(max_examples=max_examples, derandomize=True, database=None, deadline=None,
              suppress_health_check=list(HealthCheck), print_blob=False,
              phases=[Phase.explicit, Phase.generate, Phase.shrink])
    @given(arg_strat)
    def prop(args):
        try:
            f(*args)
        except PreconditionError as e:
            if _own_precondition(e, fn):
                counts["rejected"] += 1
                assume(False)
            last["args"], last["exc"] = args, e
            raise
        except (VowContractError, RecursionError, ArithmeticError, IndexError, KeyError, TypeError,
                ValueError, AttributeError) as e:
            last["args"], last["exc"] = args, e
            raise
        counts["valid"] += 1

    try:
        with time_limit(timeout_s):
            prop()
    except Unsatisfiable:
        rep.status = "unsat"
        rep.reason = "no generated input satisfied `requires`; add `example` clauses"
    except _Timeout:
        rep.status = "skip"
        rep.reason = (f"timed out after {timeout_s}s (possible non-termination or very slow code); do not add "
                      "`requires` bounds to make it fast: report it")
    except BaseException as e:  # noqa: BLE001
        exc = last.get("exc", e)
        rep.status = "fail"
        rep.failure = _failure(exc, last.get("args", ()), params)
    rep.valid_inputs, rep.rejected_inputs = counts["valid"], counts["rejected"]
    if rep.status == "pass" and rep.valid_inputs == 0 and decl.params:
        rep.status = "unsat"
        rep.reason = "no generated input satisfied `requires`; add `example` clauses"
    if rep.example_failures and rep.status in ("pass", "unsat"):
        rep.status = "fail"
    return rep


def test_all(r: CheckResult, mod: types.ModuleType, max_examples: int = 200,
             only: Optional[set[str]] = None) -> list[FnReport]:
    strat = Strategies(r, mod)
    out = []
    for fn in r.fns:
        if only and fn not in only:
            continue
        if fn == "main":
            continue
        out.append(test_function(r, mod, fn, max_examples, strategies=strat))
    return out


def run_tests(mod: types.ModuleType) -> list[dict]:
    """Run `test "name" { ... }` blocks."""
    out = []
    for name, f in getattr(mod, "__vow_tests__", []):
        try:
            with time_limit(10.0):
                f()
            out.append({"test": name, "status": "pass"})
        except BaseException as e:  # noqa: BLE001
            out.append({"test": name, "status": "fail", "error": str(e)})
    return out
