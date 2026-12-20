"""Vow types, builtin signatures, and unification."""
from __future__ import annotations

import itertools
from dataclasses import dataclass, field
from typing import Optional, Union

PRIMS = {"Int", "Bool", "Str", "Float", "Unit"}
GENERIC_ARITY = {"List": 1, "Map": 2, "Option": 1, "Result": 2}
EFFECTS = {"io", "fs", "net", "rand", "time", "env"}


@dataclass(frozen=True)
class Ty:
    name: str
    args: tuple["T", ...] = ()

    def __str__(self) -> str:
        if not self.args:
            return self.name
        return f"{self.name}[{', '.join(str(a) for a in self.args)}]"


@dataclass(frozen=True)
class TVar:
    id: int
    hint: str = "?"

    def __str__(self) -> str:
        return f"?{self.hint}{self.id}"


T = Union[Ty, TVar]

INT, BOOL, STR, FLOAT, UNIT = Ty("Int"), Ty("Bool"), Ty("Str"), Ty("Float"), Ty("Unit")
NEVER = Ty("Never")
NAT = Ty("Nat")

_ids = itertools.count(1)


def fresh(hint: str = "T") -> TVar:
    return TVar(next(_ids), hint)


def List(t: T) -> Ty: return Ty("List", (t,))
def Option(t: T) -> Ty: return Ty("Option", (t,))
def Result(t: T, e: T) -> Ty: return Ty("Result", (t, e))
def Map(k: T, v: T) -> Ty: return Ty("Map", (k, v))


@dataclass
class Builtin:
    name: str
    params: list[T]
    ret: T
    effects: tuple[str, ...] = ()
    requires: str = ""          # human text of the precondition (enforced by runtime + prover)
    doc: str = ""


def _parse_sig(s: str, tv: dict[str, TVar]) -> T:
    """Parse 'List[T]' style signature text; single capital letters are type variables."""
    s = s.strip()
    if "[" in s:
        head, rest = s.split("[", 1)
        inner = rest[:-1]
        parts, depth, cur = [], 0, ""
        for ch in inner:
            if ch == "[":
                depth += 1
            elif ch == "]":
                depth -= 1
            if ch == "," and depth == 0:
                parts.append(cur); cur = ""
            else:
                cur += ch
        parts.append(cur)
        return Ty(head, tuple(_parse_sig(p, tv) for p in parts))
    if len(s) == 1 and s.isupper():
        if s not in tv:
            tv[s] = fresh(s)
        return tv[s]
    return Ty(s)


# name -> list of overloads as (param sigs, ret sig, effects, requires, doc)
_BUILTIN_TABLE: dict[str, list[tuple[list[str], str, tuple[str, ...], str, str]]] = {
    "len": [(["List[T]"], "Nat", (), "", "number of elements"),
            (["Str"], "Nat", (), "", "number of characters"),
            (["Map[K,V]"], "Nat", (), "", "number of keys")],
    "range": [(["Int", "Int"], "List[Int]", (), "", "integers lo..hi-1 (empty if hi <= lo)")],
    "push": [(["List[T]", "T"], "List[T]", (), "", "new list with the item appended")],
    "slice": [(["List[T]", "Int", "Int"], "List[T]", (), "0 <= lo <= hi <= len(xs)", "items lo..hi-1"),
              (["Str", "Int", "Int"], "Str", (), "0 <= lo <= hi <= len(s)", "characters lo..hi-1")],
    "get": [(["List[T]", "Int"], "Option[T]", (), "", "Some(xs[i]) if i is in bounds, else None"),
            (["Map[K,V]", "K"], "Option[V]", (), "", "Some(value) if the key is present")],
    "set": [(["List[T]", "Int", "T"], "List[T]", (), "0 <= i < len(xs)", "new list with xs[i] replaced")],
    "insert": [(["Map[K,V]", "K", "V"], "Map[K,V]", (), "", "new map with key set")],
    "remove": [(["Map[K,V]", "K"], "Map[K,V]", (), "", "new map without key")],
    "has_key": [(["Map[K,V]", "K"], "Bool", (), "", "")],
    "keys": [(["Map[K,V]"], "List[K]", (), "", "keys in insertion order")],
    "values": [(["Map[K,V]"], "List[V]", (), "", "values in insertion order")],
    "empty_map": [([], "Map[K,V]", (), "", "an empty map (annotate its type)")],
    "contains": [(["List[T]", "T"], "Bool", (), "", ""), (["Str", "Str"], "Bool", (), "", "substring test")],
    "count": [(["List[T]", "T"], "Nat", (), "", "occurrences of the item")],
    "index_of": [(["List[T]", "T"], "Option[Int]", (), "", "first index of the item")],
    "sum": [(["List[Int]"], "Int", (), "", ""), (["List[Float]"], "Float", (), "", "")],
    "product": [(["List[Int]"], "Int", (), "", "")],
    "is_sorted": [(["List[T]"], "Bool", (), "", "non-decreasing order")],
    "sorted": [(["List[T]"], "List[T]", (), "", "ascending copy")],
    "reverse": [(["List[T]"], "List[T]", (), "", ""), (["Str"], "Str", (), "", "")],
    "is_permutation": [(["List[T]", "List[T]"], "Bool", (), "", "same items with same counts")],
    "all_distinct": [(["List[T]"], "Bool", (), "", "no item appears twice")],
    "min": [(["Int", "Int"], "Int", (), "", ""), (["Float", "Float"], "Float", (), "", "")],
    "max": [(["Int", "Int"], "Int", (), "", ""), (["Float", "Float"], "Float", (), "", "")],
    "min_of": [(["List[Int]"], "Option[Int]", (), "", "smallest item, None if empty")],
    "max_of": [(["List[Int]"], "Option[Int]", (), "", "largest item, None if empty")],
    "abs": [(["Int"], "Nat", (), "", ""), (["Float"], "Float", (), "", "")],
    "pow": [(["Int", "Int"], "Int", (), "exp >= 0", "base ** exp")],
    "to_str": [(["Int"], "Str", (), "", ""), (["Float"], "Str", (), "", ""),
               (["Bool"], "Str", (), "", ""), (["Str"], "Str", (), "", "")],
    "to_float": [(["Int"], "Float", (), "", "")],
    "floor": [(["Float"], "Int", (), "x is finite", "")],
    "round": [(["Float"], "Int", (), "x is finite", "round half to even")],
    "sqrt": [(["Float"], "Float", (), "x >= 0.0", "")],
    "parse_int": [(["Str"], "Option[Int]", (), "", "None unless the whole string is an integer")],
    "parse_float": [(["Str"], "Option[Float]", (), "", "")],
    "chars": [(["Str"], "List[Str]", (), "", "one-character strings")],
    "split": [(["Str", "Str"], "List[Str]", (), "sep != \"\"", "")],
    "join": [(["List[Str]", "Str"], "Str", (), "", "")],
    "trim": [(["Str"], "Str", (), "", "")],
    "lower": [(["Str"], "Str", (), "", "")],
    "upper": [(["Str"], "Str", (), "", "")],
    "starts_with": [(["Str", "Str"], "Bool", (), "", "")],
    "ends_with": [(["Str", "Str"], "Bool", (), "", "")],
    "replace": [(["Str", "Str", "Str"], "Str", (), "old != \"\"", "")],
    "map": [(["List[T]", "Fn[T,U]"], "List[U]", (), "", "f applied to every item, in order")],
    "filter": [(["List[T]", "Fn[T,Bool]"], "List[T]", (), "", "the items for which f is true, in order")],
    "fold": [(["List[T]", "A", "Fn[A,T,A]"], "A", (), "", "f(...f(f(init, xs[0]), xs[1])..., xs[n-1])")],
    "find": [(["List[T]", "Fn[T,Bool]"], "Option[T]", (), "", "the first item for which f is true")],
    "unwrap_or": [(["Option[T]", "T"], "T", (), "", ""), (["Result[T,E]", "T"], "T", (), "", "")],
    "is_some": [(["Option[T]"], "Bool", (), "", "")],
    "is_none": [(["Option[T]"], "Bool", (), "", "")],
    "is_ok": [(["Result[T,E]"], "Bool", (), "", "")],
    "is_err": [(["Result[T,E]"], "Bool", (), "", "")],
    "unreachable": [([], "Never", (), "this point is never reached", "proof obligation: path is impossible")],
    "print": [(["Str"], "Unit", ("io",), "", "write a line to standard output")],
    "eprint": [(["Str"], "Unit", ("io",), "", "write a line to standard error")],
    "read_line": [([], "Option[Str]", ("io",), "", "None at end of input")],
    "read_file": [(["Str"], "Result[Str,Str]", ("fs",), "", "")],
    "write_file": [(["Str", "Str"], "Result[Unit,Str]", ("fs",), "", "")],
    "random_int": [(["Int", "Int"], "Int", ("rand",), "lo <= hi", "uniform in lo..hi inclusive")],
    "now_ms": [([], "Int", ("time",), "", "milliseconds since the epoch")],
    "env_var": [(["Str"], "Option[Str]", ("env",), "", "")],
    "args": [([], "List[Str]", ("env",), "", "command-line arguments")],
}


def builtin_overloads(name: str) -> Optional[list[Builtin]]:
    rows = _BUILTIN_TABLE.get(name)
    if rows is None:
        return None
    out = []
    for params, ret, eff, req, doc in rows:
        tv: dict[str, TVar] = {}
        out.append(Builtin(name, [_parse_sig(p, tv) for p in params], _parse_sig(ret, tv), eff, req, doc))
    return out


def builtin_names() -> list[str]:
    return sorted(_BUILTIN_TABLE)


def builtin_table() -> dict:
    return _BUILTIN_TABLE


@dataclass
class Subst:
    """Union-find style substitution for type variables."""
    m: dict[int, T] = field(default_factory=dict)

    def resolve(self, t: T) -> T:
        while isinstance(t, TVar) and t.id in self.m:
            t = self.m[t.id]
        if isinstance(t, Ty) and t.args:
            return Ty(t.name, tuple(self.resolve(a) for a in t.args))
        return t

    def occurs(self, v: TVar, t: T) -> bool:
        t = self.resolve(t)
        if isinstance(t, TVar):
            return t.id == v.id
        return any(self.occurs(v, a) for a in t.args)

    def unify(self, a: T, b: T, base_of) -> bool:
        """Structural unification; refinement types unify with their base type
        (the coercion is checked separately as a proof obligation)."""
        a, b = self.resolve(a), self.resolve(b)
        if isinstance(a, TVar):
            if isinstance(b, TVar) and b.id == a.id:
                return True
            if self.occurs(a, b):
                return False
            self.m[a.id] = b
            return True
        if isinstance(b, TVar):
            return self.unify(b, a, base_of)
        if a.name == "Never" or b.name == "Never":
            return True
        if a.name != b.name:
            ra, rb = base_of(a), base_of(b)
            if ra.name == rb.name and not ra.args and not rb.args:
                return True
            return False
        if len(a.args) != len(b.args):
            return False
        return all(self.unify(x, y, base_of) for x, y in zip(a.args, b.args))
