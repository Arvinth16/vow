"""Vow runtime: the small library that compiled Vow programs import.

It defines Option/Result, the contract decorator, checked operators (bounds, Euclidean
division), and the builtin functions. `vow build --standalone` inlines this file so the
output has no dependency on Vow at all.
"""
from __future__ import annotations

import functools
import math
import os
import sys
from dataclasses import dataclass
from typing import Any, Callable, Generic, TypeVar

T = TypeVar("T")
E = TypeVar("E")

CHECKS = os.environ.get("VOW_CHECKS", "1") != "0"


def _show(v) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (list, tuple)):
        return "[" + ", ".join(_show(x) for x in v) + "]"
    if isinstance(v, str):
        return '"' + v.replace("\\", "\\\\").replace('"', '\\"') + '"'
    return repr(v)


class VowContractError(AssertionError):
    """A contract or proof obligation failed at run time."""

    def __init__(self, kind: str, obligation: str, message: str, values: dict | None = None):
        self.kind, self.obligation, self.values = kind, obligation, values or {}
        detail = (" with {" + ", ".join(f"{k}: {_show(v)}" for k, v in self.values.items()) + "}"
                  if self.values else "")
        super().__init__(f"[{obligation}] {kind}: {message}{detail}")


class PreconditionError(VowContractError):
    """The caller broke a function's `requires` (the caller's bug, not the callee's)."""


class Unreachable(VowContractError):
    def __init__(self, where: str = ""):
        super().__init__("unreachable", where or "?", "reached code marked unreachable")


# ---------------------------------------------------------------- Option / Result

@dataclass(frozen=True)
class Some(Generic[T]):
    value: T

    def __repr__(self) -> str:
        return f"Some({self.value!r})"


class _Nothing:
    _inst = None

    def __new__(cls):
        if cls._inst is None:
            cls._inst = super().__new__(cls)
        return cls._inst

    def __repr__(self) -> str:
        return "None"

    def __eq__(self, other: object) -> bool:
        return isinstance(other, _Nothing)

    def __hash__(self) -> int:
        return 0


NONE = _Nothing()


@dataclass(frozen=True)
class Ok(Generic[T]):
    value: T

    def __repr__(self) -> str:
        return f"Ok({self.value!r})"


@dataclass(frozen=True)
class Err(Generic[E]):
    error: E

    def __repr__(self) -> str:
        return f"Err({self.error!r})"


# ---------------------------------------------------------------- contracts

def fail(kind: str, ob: str, msg: str, **values: Any) -> None:
    raise VowContractError(kind, ob, msg, values)


def check(cond: bool, ob: str, msg: str, kind: str = "assert") -> None:
    if CHECKS and not cond:
        raise VowContractError(kind, ob, msg)


_measures: dict[str, list[int]] = {}
_depth = 0   # > 0 while Vow code is running; only calls from Python need their arguments frozen


def freeze(v: Any) -> Any:
    """Vow values are immutable: Python lists (from callers) become tuples, deeply."""
    if isinstance(v, list):
        return tuple(freeze(x) for x in v)
    if isinstance(v, tuple) and any(isinstance(x, (list, dict)) for x in v):
        return tuple(freeze(x) for x in v)
    if isinstance(v, dict) and any(isinstance(x, list) for x in v.values()):
        return {k: freeze(x) for k, x in v.items()}
    return v


class Contract:
    """A function's contract, checked inline by the generated code so each Vow call costs one Python frame:

        _tok = _c_f.enter((a, b)); a, b = _tok[0]
        try:
            ... return _c_f.exit(value, _tok) ...
        finally:
            _c_f.leave(_tok)

    pre/post: lists of (predicate, obligation id, text). params: (index, checker, text) for refinement-typed
    parameters. ret: (checker, text) for a refinement-typed result. measure: (fn(*args) -> int, obligation id,
    key) for recursive functions; the key is shared by a group of mutually recursive functions.
    """
    __slots__ = ("name", "pre", "post", "params", "ret", "measure", "argnames")

    def __init__(self, name: str, pre=(), post=(), params=(), ret=None, measure=None, argnames=()):
        self.name, self.pre, self.post, self.params = name, pre, post, params
        self.ret, self.measure, self.argnames = ret, measure, argnames

    def enter(self, args: tuple) -> list:
        """Freeze arguments from Python, check the precondition and measure; returns the call's token
        [args, measure stack or None, open]."""
        global _depth
        if _depth == 0:   # called from Python: freeze its lists. Vow values are already frozen.
            args = tuple(freeze(a) for a in args)
        stack = None
        if CHECKS:
            name = self.name
            for idx, chk, text in self.params:
                if not chk(args[idx]):
                    raise PreconditionError("refinement", f"{name}:param{idx}",
                                            f"argument {text} breaks its type's refinement", {"value": args[idx]})
            for p, ob, text in self.pre:
                if not p(*args):
                    raise PreconditionError("requires", ob, f"precondition of {name} failed: {text}",
                                            dict(zip(self.argnames, args)))
            if self.measure is not None:
                mfn, mob = self.measure[0], self.measure[1]
                m = mfn(*args)
                stack = _measures.setdefault(self.measure[2] if len(self.measure) > 2 else name, [])
                if stack and m < 0:
                    fail("decreases", mob, f"measure of {name} is negative at a recursive call", measure=m)
                if stack and not m < stack[-1]:
                    fail("decreases", mob, f"measure of {name} did not decrease", before=stack[-1], after=m)
                stack.append(m)
        _depth += 1
        return [args, stack, True]

    def leave(self, tok: list) -> None:
        global _depth
        if tok[2]:
            tok[2] = False
            _depth -= 1
            if tok[1] is not None:
                tok[1].pop()

    def exit(self, result: Any, tok: list) -> Any:
        """Leave the call, then check the result against the refinement and every ensures."""
        self.leave(tok)
        if CHECKS:
            if self.ret is not None and not self.ret[0](result):
                fail("refinement", f"{self.name}:return", f"result breaks the refinement of {self.ret[1]}",
                     result=result)
            args = tok[0]
            for p, ob, text in self.post:
                if not p(*args, result):
                    vals = dict(zip(self.argnames, args))
                    vals["result"] = result
                    raise VowContractError("ensures", ob, f"{self.name} broke its promise: {text}", vals)
        return result


def contract(name: str, pre=(), post=(), params=(), ret=None, measure=None):
    """Decorator form, used by modules generated before 0.2 (two Python frames per call)."""
    def deco(fn: Callable) -> Callable:
        c = Contract(name, pre, post, params, ret, measure,
                     fn.__code__.co_varnames[: fn.__code__.co_argcount])

        @functools.wraps(fn)
        def wrapper(*args):
            tok = c.enter(args)
            try:
                result = fn(*tok[0])
            finally:
                c.leave(tok)
            return c.exit(result, tok)
        wrapper.__vow_contract__ = (pre, post)  # type: ignore[attr-defined]
        return wrapper
    return deco


def refine(value: Any, pred: Callable[[Any], bool], ob: str, tyname: str) -> Any:
    if CHECKS and not pred(value):
        raise VowContractError("refinement", ob, f"value does not satisfy {tyname}", {"value": value})
    return value


def measure_nonneg(m: int, ob: str) -> int:
    if CHECKS and m < 0:
        fail("decreases", ob, "loop measure is negative while the loop continues", measure=m)
    return m


def measure_decreased(before: int, after: int, ob: str) -> None:
    if CHECKS and not after < before:
        fail("decreases", ob, "loop measure did not decrease", before=before, after=after)


def extern(path: str) -> Callable:
    """A Python function called from Vow. While it runs we are outside Vow again (so Vow functions it
    calls freeze their arguments), and its result is frozen on the way back in."""
    import importlib
    mod, _, attr = path.rpartition(".")
    target = getattr(importlib.import_module(mod), attr)

    def call(*args):
        global _depth
        saved, _depth = _depth, 0
        try:
            return freeze(target(*args))
        finally:
            _depth = saved
    return call


def hole(where: str) -> Any:
    raise VowContractError("hole", where, "executed a hole (unfinished code)")


def unreachable(_ob: str = "") -> Any:
    raise Unreachable(_ob)


# ---------------------------------------------------------------- checked operators

def index(xs: Any, i: int, ob: str) -> Any:
    if not (0 <= i < len(xs)):
        raise VowContractError("index", ob, "index out of bounds", {"index": i, "len": len(xs)})
    return xs[i]


def div(a: int, b: int, ob: str) -> int:
    """Euclidean division: the remainder is always >= 0 (matches the SMT solver)."""
    if b == 0:
        raise VowContractError("div", ob, "division by zero", {"dividend": a})
    q = a // b
    if a - q * b < 0:
        q += 1
    return q


def mod(a: int, b: int, ob: str) -> int:
    if b == 0:
        raise VowContractError("div", ob, "modulo by zero", {"dividend": a})
    return a - div(a, b, ob) * b


def fdiv(a: float, b: float, ob: str) -> float:
    if b == 0.0:
        raise VowContractError("div", ob, "division by zero", {"dividend": a})
    return a / b


def implies(a: bool, b: Callable[[], bool]) -> bool:
    return (not a) or b()


# ---------------------------------------------------------------- builtins (pure)

def _req(cond: bool, _ob: str, name: str, text: str, **vals: Any) -> None:
    if CHECKS and not cond:
        raise VowContractError("builtin", _ob or name, f"precondition of {name}: {text}", vals)


def len_(x: Any) -> int: return len(x)
def range_(lo: int, hi: int) -> tuple: return tuple(range(lo, hi))
def push(xs: tuple, v: Any) -> tuple: return tuple(xs) + (v,)


def slice_(xs: Any, lo: int, hi: int, _ob: str = "") -> Any:
    _req(0 <= lo <= hi <= len(xs), _ob, "slice", "0 <= lo <= hi <= len", lo=lo, hi=hi, len=len(xs))
    return xs[lo:hi]


def get(c: Any, k: Any) -> Any:
    if isinstance(c, dict):
        return Some(c[k]) if k in c else NONE
    return Some(c[k]) if isinstance(k, int) and 0 <= k < len(c) else NONE


def set_(xs: tuple, i: int, v: Any, _ob: str = "") -> tuple:
    _req(0 <= i < len(xs), _ob, "set", "0 <= i < len(xs)", i=i, len=len(xs))
    return tuple(xs[:i]) + (v,) + tuple(xs[i + 1:])


def insert(m: dict, k: Any, v: Any) -> dict: return {**m, k: v}
def remove(m: dict, k: Any) -> dict: return {kk: vv for kk, vv in m.items() if kk != k}
def has_key(m: dict, k: Any) -> bool: return k in m
def keys(m: dict) -> tuple: return tuple(m.keys())
def values(m: dict) -> tuple: return tuple(m.values())
def empty_map() -> dict: return {}
def contains(c: Any, v: Any) -> bool: return v in c
def count(xs: tuple, v: Any) -> int: return sum(1 for x in xs if x == v)


def index_of(xs: tuple, v: Any) -> Any:
    for i, x in enumerate(xs):
        if x == v:
            return Some(i)
    return NONE


def sum_(xs: tuple) -> Any: return sum(xs) if xs else 0
def product(xs: tuple) -> int: return math.prod(xs)
def is_sorted(xs: tuple) -> bool: return all(xs[i] <= xs[i + 1] for i in range(len(xs) - 1))
def sorted_(xs: tuple) -> tuple: return tuple(sorted(xs))
def reverse(x: Any) -> Any: return x[::-1]


def is_permutation(a: tuple, b: tuple) -> bool:
    if len(a) != len(b):
        return False
    rest = list(b)
    for x in a:
        for i, y in enumerate(rest):
            if x == y:
                del rest[i]
                break
        else:
            return False
    return True


def all_distinct(xs: tuple) -> bool:
    return all(xs[i] != xs[j] for i in range(len(xs)) for j in range(i + 1, len(xs)))


def min_(a: Any, b: Any) -> Any: return a if a <= b else b
def max_(a: Any, b: Any) -> Any: return a if a >= b else b
def min_of(xs: tuple) -> Any: return Some(min(xs)) if xs else NONE
def max_of(xs: tuple) -> Any: return Some(max(xs)) if xs else NONE
def abs_(x: Any) -> Any: return -x if x < 0 else x


def pow_(b: int, e: int, _ob: str = "") -> int:
    _req(e >= 0, _ob, "pow", "exp >= 0", exp=e)
    return b ** e


def to_str(x: Any) -> str:
    if isinstance(x, bool):
        return "true" if x else "false"
    return str(x)


def to_float(x: int) -> float: return float(x)


def floor(x: float, _ob: str = "") -> int:
    _req(math.isfinite(x), _ob, "floor", "x is finite", x=x)
    return math.floor(x)


def round_(x: float, _ob: str = "") -> int:
    _req(math.isfinite(x), _ob, "round", "x is finite", x=x)
    return round(x)


def sqrt(x: float, _ob: str = "") -> float:
    _req(x >= 0.0, _ob, "sqrt", "x >= 0.0", x=x)
    return math.sqrt(x)


def parse_int(s: str) -> Any:
    t = s.strip()
    body = t[1:] if t[:1] in "+-" else t
    return Some(int(t)) if body.isdigit() and body.isascii() else NONE


def parse_float(s: str) -> Any:
    try:
        v = float(s)
    except ValueError:
        return NONE
    return Some(v) if math.isfinite(v) else NONE


def chars(s: str) -> tuple: return tuple(s)


def split(s: str, sep: str, _ob: str = "") -> tuple:
    _req(sep != "", _ob, "split", 'sep != ""')
    return tuple(s.split(sep))


def join(xs: tuple, sep: str) -> str: return sep.join(xs)
def trim(s: str) -> str: return s.strip()
def lower(s: str) -> str: return s.lower()
def upper(s: str) -> str: return s.upper()
def starts_with(s: str, p: str) -> bool: return s.startswith(p)
def ends_with(s: str, p: str) -> bool: return s.endswith(p)


def replace(s: str, old: str, new: str, _ob: str = "") -> str:
    _req(old != "", _ob, "replace", 'old != ""')
    return s.replace(old, new)


def unwrap_or(o: Any, d: Any) -> Any:
    if isinstance(o, (Some, Ok)):
        return o.value
    return d


def is_some(o: Any) -> bool: return isinstance(o, Some)
def is_none(o: Any) -> bool: return o is NONE or isinstance(o, _Nothing)
def is_ok(r: Any) -> bool: return isinstance(r, Ok)
def is_err(r: Any) -> bool: return isinstance(r, Err)


# ---------------------------------------------------------------- builtins (effects)

def print_(s: str) -> None: print(s)
def eprint(s: str) -> None: print(s, file=sys.stderr)


def read_line() -> Any:
    line = sys.stdin.readline()
    return NONE if line == "" else Some(line.rstrip("\n"))


def read_file(path: str) -> Any:
    try:
        with open(path, encoding="utf-8") as f:
            return Ok(f.read())
    except OSError as exc:
        return Err(str(exc))


def write_file(path: str, text: str) -> Any:
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return Ok(None)
    except OSError as exc:
        return Err(str(exc))


def random_int(lo: int, hi: int, _ob: str = "") -> int:
    import random
    _req(lo <= hi, _ob, "random_int", "lo <= hi", lo=lo, hi=hi)
    return random.randint(lo, hi)


def now_ms() -> int:
    import time
    return int(time.time() * 1000)


def env_var(name: str) -> Any:
    v = os.environ.get(name)
    return NONE if v is None else Some(v)


def args() -> tuple: return tuple(sys.argv[1:])


# Vow builtin name -> runtime attribute (names that clash with Python get a trailing _)
def map_(xs, f): return tuple(f(x) for x in xs)
def filter_(xs, f): return tuple(x for x in xs if f(x))
def find(xs, f): return next((Some(x) for x in xs if f(x)), NONE)
def fold(xs, init, f):
    acc = init
    for x in xs:
        acc = f(acc, x)
    return acc


BUILTIN_ATTR = {n: (n + "_" if n in {"len", "range", "slice", "set", "sum", "sorted", "min", "max",
                                     "abs", "pow", "round", "print", "map", "filter"} else n)
                for n in ["len", "range", "push", "slice", "get", "set", "insert", "remove", "has_key",
                          "keys", "values", "empty_map", "contains", "count", "index_of", "sum",
                          "product", "is_sorted", "sorted", "reverse", "is_permutation", "all_distinct",
                          "min", "max", "min_of", "max_of", "abs", "pow", "to_str", "to_float", "floor",
                          "round", "sqrt", "parse_int", "parse_float", "chars", "split", "join", "trim",
                          "lower", "upper", "starts_with", "ends_with", "replace", "unwrap_or", "is_some",
                          "is_none", "is_ok", "is_err", "unreachable", "print", "eprint", "read_line",
                          "read_file", "write_file", "random_int", "now_ms", "env_var", "args", "map",
                          "filter", "fold", "find"]}
