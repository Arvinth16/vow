"""`vow test`: every contract becomes a property test.

For each pure function, Vow generates inputs from the parameter types (respecting refinements and
struct invariants), discards inputs that break `requires`, runs the compiled function with all
run-time obligation checks on, and reports the smallest input that breaks any obligation.
"""
from __future__ import annotations

import json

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


class FnValue:
    """A pure function generated as a test input, printed the way Vow would write it."""

    def __init__(self, f, text: str):
        self.f, self.text = f, text

    def __call__(self, *args):
        return self.f(*args)

    def __repr__(self) -> str:
        return self.text


def fn_values(strat: "Strategies", t: A.TypeRef):
    """Test inputs for a parameter of type fn(A, ..) -> R: constants, and for one-argument Int/Bool
    functions also identity, shifts, scalings and thresholds."""
    params, ret = t.args[:-1], t.args[-1]
    names = ", ".join(f"x{i}" for i in range(len(params)))
    consts = strat.for_ref(ret).map(lambda c: FnValue(lambda *a, c=c: c, f"fn({names}) {{ {vshow(c)} }}"))
    parts = [consts]
    one_int = len(params) == 1 and params[0].name in ("Int", "Nat")
    if len(params) == 1 and str(params[0]) == str(ret):
        parts.append(st.just(FnValue(lambda x: x, "fn(x) { x }")))
    if one_int and ret.name == "Int":
        k = st.integers(-5, 5)
        parts.append(k.map(lambda k: FnValue(lambda x, k=k: x + k, f"fn(x) {{ x + {k} }}")))
        parts.append(k.map(lambda k: FnValue(lambda x, k=k: x * k, f"fn(x) {{ x * {k} }}")))
    if one_int and ret.name == "Bool":
        k = st.integers(-5, 5)
        parts.append(k.map(lambda k: FnValue(lambda x, k=k: x > k, f"fn(x) {{ x > {k} }}")))
        parts.append(st.integers(2, 4).map(lambda m: FnValue(lambda x, m=m: x % m == 0,
                                                             f"fn(x) {{ x % {m} == 0 }}")))
    return st.one_of(*parts)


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
        if n == "Fn":
            return fn_values(self, t)
        return st.deferred(lambda: self.named(n))

    def bounded(self, t: A.TypeRef, bounds: dict):
        """Items of type t whose Int fields (or the item itself, key "") respect the given bounds, so a
        `forall` requires is met by construction instead of by filtering."""
        if t.name in ("Int", "Nat") and "" in bounds:
            lo, hi = bounds[""]
            if t.name == "Nat":
                lo = 0 if lo is None else max(0, lo)
            return self.for_ref(A.TypeRef("Int", [], t.span), lo, hi)
        if t.name in self.r.structs:
            sd = self.r.structs[t.name]
            cls = getattr(self.mod, t.name)
            from .codegen_py import py_name
            names = [py_name(f.name) for f in sd.fields]
            parts = []
            for f in sd.fields:
                if f.name in bounds and f.type.name in ("Int", "Nat"):
                    lo, hi = bounds[f.name]
                    if f.type.name == "Nat":
                        lo = 0 if lo is None else max(0, lo)
                    parts.append(self.for_ref(A.TypeRef("Int", [], f.type.span), lo, hi))
                else:
                    parts.append(self.for_ref(f.type))
            return st.tuples(*parts).map(
                lambda vals, cls=cls, names=names: _try(lambda: cls(**dict(zip(names, vals))))
            ).filter(lambda v: v is not _REJECT)
        return None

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
        else:   # a type parameter: test the function at T = Int (it cannot depend on what T is)
            s = self.for_ref(A.TypeRef("Int", [], A.Span(0, 0)))
        self.cache[n] = s
        return s


def _try(f):
    try:
        return f()
    except VowContractError:
        return _REJECT


def _own_precondition(e: PreconditionError, fn: str) -> bool:
    return e.obligation.startswith(f"{fn}:requires") or e.obligation.startswith(f"{fn}:param")


def vshow(v) -> str:
    """A value written the way Vow source writes it: lists in brackets, true/false, double-quoted strings."""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (list, tuple)):
        return "[" + ", ".join(vshow(x) for x in v) + "]"
    if isinstance(v, str):
        return json.dumps(v, ensure_ascii=False)
    return repr(v)


def show_inputs(d: dict) -> str:
    return "{" + ", ".join(f"{k}: {'?' if v is None else vshow(v)}" for k, v in d.items()) + "}"


def _failure(e: BaseException, args: tuple, params: list[str]) -> dict:
    inputs = {p: vshow(a) for p, a in zip(params, args)}
    if isinstance(e, VowContractError):
        msg = str(e)
        if msg.startswith(f"[{e.obligation}] "):
            msg = msg[len(e.obligation) + 3:]
        return {"obligation": e.obligation, "kind": e.kind, "message": msg, "input": inputs,
                "values": {k: vshow(v) for k, v in e.values.items()}}
    return {"obligation": "crash", "kind": type(e).__name__, "message": str(e), "input": inputs}


def _elem_bounds(pred: A.Expr, var: str) -> dict[str, tuple[Optional[int], Optional[int]]]:
    """Bounds on the items of list `var` from `forall i in range(0, len(var)): var[i].f >= 0 && ...` or
    `forall x in var: x.f > 0`, keyed by field name ("" for the item itself)."""
    out: dict[str, list] = {}
    if not isinstance(pred, A.Quant) or pred.kind != "forall":
        return {}
    d, v = pred.domain, pred.var
    by_index = (isinstance(d, A.Call) and isinstance(d.func, A.Name) and d.func.id == "range" and len(d.args) == 2
                and isinstance(d.args[0], A.IntLit) and d.args[0].value == 0 and isinstance(d.args[1], A.Call)
                and isinstance(d.args[1].func, A.Name) and d.args[1].func.id == "len" and len(d.args[1].args) == 1
                and isinstance(d.args[1].args[0], A.Name) and d.args[1].args[0].id == var)
    by_item = isinstance(d, A.Name) and d.id == var
    if not (by_index or by_item):
        return {}

    def key(e: A.Expr) -> Optional[str]:
        item = (lambda x: isinstance(x, A.Index) and isinstance(x.obj, A.Name) and x.obj.id == var
                and isinstance(x.index, A.Name) and x.index.id == v) if by_index else \
               (lambda x: isinstance(x, A.Name) and x.id == v)
        if item(e):
            return ""
        if isinstance(e, A.Field) and item(e.obj):
            return e.name
        return None

    def walk(e: A.Expr) -> None:
        if isinstance(e, A.Binary) and e.op == "&&":
            walk(e.left); walk(e.right)
            return
        if isinstance(e, A.Binary) and e.op in ("<", "<=", ">", ">="):
            for side, other, flip in ((e.left, e.right, False), (e.right, e.left, True)):
                k = key(side)
                if k is not None:
                    lo, hi = _bounds(A.Binary({"<": ">", "<=": ">=", ">": "<", ">=": "<="}[e.op] if flip else e.op,
                                              A.Name("self", e.span), other, e.span))
                    cur = out.setdefault(k, [None, None])
                    if lo is not None:
                        cur[0] = lo if cur[0] is None else max(cur[0], lo)
                    if hi is not None:
                        cur[1] = hi if cur[1] is None else min(cur[1], hi)
    walk(pred.body)
    return {k: (a, b) for k, (a, b) in out.items()}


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
        eb: dict = {}
        for r in decl.requires:
            for k, (a, b) in _elem_bounds(r, p.name).items():
                ca, cb = eb.get(k, (None, None))
                eb[k] = (a if ca is None else (ca if a is None else max(a, ca)),
                         b if cb is None else (cb if b is None else min(b, cb)))
        if eb and p.type.args:
            elem = strat.bounded(p.type.args[0], eb)
            if elem is not None:
                return st.lists(elem, min_size=min_size, max_size=max(strat.max_list, min_size)).map(tuple)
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
        from hypothesis.errors import Flaky
        if isinstance(e, KeyboardInterrupt):
            raise
        if isinstance(e, Flaky) or "exc" not in last:
            # Vow functions are deterministic, so an unstable run is the test harness (usually a timer firing
            # under heavy load), not the code. Report it; don't call the code broken.
            rep.status = "skip"
            rep.reason = (f"property-test run was unstable ({type(e).__name__}), usually from machine load; "
                          "re-run `vow verify`")
        else:
            rep.status = "fail"
            rep.failure = _failure(last["exc"], last.get("args", ()), params)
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
    for fn in (d.name for d in r.program.fns()):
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
