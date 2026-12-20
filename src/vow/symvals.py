"""Symbolic values for the prover: how Vow values are represented in z3."""
from __future__ import annotations

import itertools
from dataclasses import dataclass
from typing import Optional, Union

import z3

from .vtypes import T, Ty, TVar


class Unsupported(Exception):
    """The construct is outside the provable fragment; obligations fall back to tests."""


_ids = itertools.count()

# z3's string alphabet stops at U+2FFFF; Python's goes to U+10FFFF. Facts about characters near z3's
# top can be true for z3 and false for Python, so literals with characters from U+20000 up stay out
# of the provable fragment.
_Z3_SAFE_MAX = 0x20000


def str_val(text: str) -> "z3.SeqRef":
    """The exact z3 string for a Python string. z3.StringVal decodes `\\u{..}` escapes in its input, so
    every character outside printable ASCII (and every backslash) is passed as an explicit escape."""
    if any(ord(c) >= _Z3_SAFE_MAX for c in text):
        raise Unsupported("string literal with characters above U+1FFFF (outside the solver's alphabet)")
    return z3.StringVal("".join(c if 32 <= ord(c) < 127 and c != "\\" else "\\u{%x}" % ord(c)
                                for c in text))


def uid(base: str) -> str:
    return f"{base}!{next(_ids)}"


@dataclass
class SymStruct:
    name: str
    fields: dict[str, "Val"]


@dataclass
class SymList:
    """A list as an array plus a length (quantifiers over arrays are far easier for z3 than seqs)."""
    arr: z3.ArrayRef
    len: z3.ArithRef

    def at(self, i) -> z3.ExprRef:
        return self.arr[i]

    def in_bounds(self, i) -> z3.BoolRef:
        return z3.And(i >= 0, i < self.len)


@dataclass
class SymSum:
    """An enum, Option or Result: a tag plus payload slots for every variant."""
    key: str                         # e.g. "Option[Int]" or "Shape"
    variants: list[str]
    tag: z3.ArithRef
    payloads: dict[str, list["Val"]]

    def is_(self, variant: str) -> z3.BoolRef:
        return self.tag == self.variants.index(variant)


Val = Union[z3.ExprRef, SymStruct, SymSum, SymList, None]


class Types:
    """Bridges Vow types to z3 sorts and fresh symbolic values."""

    def __init__(self, r):
        self.r = r
        self.uf_cache: dict[str, z3.FuncDeclRef] = {}

    def base(self, t: T) -> T:
        if isinstance(t, TVar):
            raise Unsupported("unresolved type")
        seen = 0
        while t.name == "Nat" or t.name in self.r.refinements:
            if t.name == "Nat":
                return Ty("Int")
            t = self.ref(self.r.refinements[t.name].base)
            seen += 1
            if seen > 20:
                raise Unsupported("refinement cycle")
        return t

    def ref(self, tr) -> T:
        if tr.name in ("Int", "Float", "Bool", "Str", "Unit", "Nat"):
            return Ty(tr.name)
        return Ty(tr.name, tuple(self.ref(a) for a in tr.args))

    def sort(self, t: T) -> z3.SortRef:
        b = self.base(t)
        if b.name == "Int":
            return z3.IntSort()
        if b.name == "Bool":
            return z3.BoolSort()
        if b.name == "Str":
            return z3.StringSort()
        raise Unsupported(f"values of type {t} inside lists or quantifiers")

    def variants(self, b: Ty) -> list[tuple[str, list[T]]]:
        if b.name == "Option":
            return [("Some", [b.args[0]]), ("None", [])]
        if b.name == "Result":
            return [("Ok", [b.args[0]]), ("Err", [b.args[1]])]
        ed = self.r.enums[b.name]
        return [(f"{ed.name}.{v.name}", [self.ref(f.type) for f in v.fields]) for v in ed.variants]

    def fresh(self, t: T, name: str) -> tuple[Val, list[z3.BoolRef]]:
        """A fresh symbolic value of type t, plus the facts its type guarantees."""
        b = self.base(t)
        facts: list[z3.BoolRef] = []
        if b.name == "Unit":
            return None, facts
        if b.name == "Float" or b.name == "Map":
            raise Unsupported(f"{b.name} values")
        if b.name in ("Int", "Bool", "Str"):
            v = z3.Const(uid(name), self.sort(b))
        elif b.name == "List":
            es = self.sort(b.args[0])
            n = z3.Int(uid(f"len({name})"))
            v = SymList(z3.Array(uid(name), z3.IntSort(), es), n)
            facts.append(n >= 0)
        elif b.name in self.r.structs:
            sd = self.r.structs[b.name]
            fields = {}
            for f in sd.fields:
                fv, ff = self.fresh(self.ref(f.type), f"{name}.{f.name}")
                fields[f.name] = fv
                facts += ff
            v = SymStruct(b.name, fields)
        elif b.name in ("Option", "Result") or b.name in self.r.enums:
            vs = self.variants(b)
            tag = z3.Int(uid(f"{name}.tag"))
            facts += [tag >= 0, tag < len(vs)]
            payloads = {}
            for vname, ftys in vs:
                vals = []
                for i, ft in enumerate(ftys):
                    fv, ff = self.fresh(ft, f"{name}.{vname}.{i}")
                    vals.append(fv)
                    facts += [z3.Implies(tag == [x[0] for x in vs].index(vname), f) for f in ff]
                payloads[vname] = vals
            v = SymSum(str(b), [x[0] for x in vs], tag, payloads)
        else:
            raise Unsupported(f"type {t}")
        facts += self.refinement_facts(t, v)
        return v, facts

    def refinement_facts(self, t: T, v: Val) -> list[z3.BoolRef]:
        """Facts implied by t's refinement predicate (filled in by the prover, which can evaluate)."""
        hook = getattr(self, "refine_hook", None)
        return hook(t, v) if hook else []


def sym_eq(a: Val, b: Val) -> z3.BoolRef:
    if a is None and b is None:
        return z3.BoolVal(True)
    if isinstance(a, SymStruct) and isinstance(b, SymStruct):
        return z3.And(*[sym_eq(a.fields[k], b.fields[k]) for k in a.fields]) if a.fields else z3.BoolVal(True)
    if isinstance(a, SymList) and isinstance(b, SymList):
        k = z3.Int(uid("k"))
        return z3.And(a.len == b.len, z3.ForAll([k], z3.Implies(a.in_bounds(k), a.arr[k] == b.arr[k])))
    if isinstance(a, SymSum) and isinstance(b, SymSum):
        cases = []
        for i, vname in enumerate(a.variants):
            pa, pb = a.payloads[vname], b.payloads[vname]
            same = z3.And(*[sym_eq(x, y) for x, y in zip(pa, pb)]) if pa else z3.BoolVal(True)
            cases.append(z3.And(a.tag == i, b.tag == i, same))
        return z3.Or(*cases)
    if isinstance(a, z3.ExprRef) and isinstance(b, z3.ExprRef):
        return a == b
    raise Unsupported("comparison of mixed values")


def merge(c: z3.BoolRef, a: Val, b: Val) -> Val:
    if a is None and b is None:
        return None
    if isinstance(a, SymStruct) and isinstance(b, SymStruct):
        return SymStruct(a.name, {k: merge(c, a.fields[k], b.fields[k]) for k in a.fields})
    if isinstance(a, SymList) and isinstance(b, SymList):
        return SymList(z3.If(c, a.arr, b.arr), z3.If(c, a.len, b.len))
    if isinstance(a, SymSum) and isinstance(b, SymSum):
        return SymSum(a.key, a.variants, z3.If(c, a.tag, b.tag),
                      {k: [merge(c, x, y) for x, y in zip(a.payloads[k], b.payloads[k])] for k in a.payloads})
    if isinstance(a, z3.ExprRef) and isinstance(b, z3.ExprRef):
        return z3.If(c, a, b)
    raise Unsupported("merging mixed values")


def to_python(model: z3.ModelRef, v: Val) -> Optional[object]:
    """Concrete Python value for simple symbolic values (None if not representable)."""
    if isinstance(v, z3.ArithRef):
        val = model.eval(v, model_completion=True)
        return val.as_long() if z3.is_int_value(val) else None
    if isinstance(v, z3.BoolRef):
        return z3.is_true(model.eval(v, model_completion=True))
    if isinstance(v, z3.SeqRef) and v.is_string():
        val = model.eval(v, model_completion=True)
        return val.as_string() if z3.is_string_value(val) else None
    if isinstance(v, SymList):
        n = model.eval(v.len, model_completion=True)
        if not z3.is_int_value(n):
            return None
        out = []
        for i in range(min(n.as_long(), 50)):
            e = model.eval(v.arr[i], model_completion=True)
            if z3.is_int_value(e):
                out.append(e.as_long())
            elif z3.is_true(e) or z3.is_false(e):
                out.append(z3.is_true(e))
            elif z3.is_string_value(e):
                out.append(e.as_string())
            else:
                return None
        return tuple(out)
    return None
