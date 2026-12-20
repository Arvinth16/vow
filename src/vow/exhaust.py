"""Match exhaustiveness (a small version of Maranget's usefulness algorithm).

Returns a witness: a pattern, as text, that no arm covers, or None if the match is total.
"""
from __future__ import annotations

from typing import Callable, Optional

from . import syntax as A
from .vtypes import T, Ty

WILD = A.Pattern("wild")

# ctor_table(ty) -> list of (ctor_name, field_types) or None for infinite types
CtorTable = Callable[[T], Optional[list[tuple[str, list[T]]]]]


def _is_wild(p: A.Pattern) -> bool:
    return p.kind in ("wild", "bind")


def _ctor_name_matches(p: A.Pattern, cname: str) -> bool:
    if p.kind == "ctor":
        return p.name == cname
    if p.kind == "lit" and isinstance(p.lit, A.BoolLit):
        return ("true" if p.lit.value else "false") == cname
    return False


def missing(rows: list[list[A.Pattern]], tys: list[T], ctors: CtorTable) -> Optional[list[str]]:
    if not tys:
        return None if rows else []
    ty = tys[0]
    table = ctors(ty)
    if table is None:
        default = [r[1:] for r in rows if _is_wild(r[0])]
        w = missing(default, tys[1:], ctors)
        return None if w is None else ["_"] + w
    for cname, ftys in table:
        spec: list[list[A.Pattern]] = []
        for r in rows:
            p = r[0]
            if _is_wild(p):
                spec.append([WILD] * len(ftys) + r[1:])
            elif _ctor_name_matches(p, cname):
                args = list(p.args) + [WILD] * (len(ftys) - len(p.args))
                spec.append(args[: len(ftys)] + r[1:])
        w = missing(spec, list(ftys) + tys[1:], ctors)
        if w is not None:
            args, rest = w[: len(ftys)], w[len(ftys):]
            shown = cname if not ftys else f"{cname}({', '.join(args)})"
            return [shown] + rest
    return None


def witness(arms: list[A.Pattern], ty: T, ctors: CtorTable) -> Optional[str]:
    w = missing([[p] for p in arms], [ty], ctors)
    return None if w is None else w[0]


def bool_ctors() -> list[tuple[str, list[T]]]:
    return [("true", []), ("false", [])]


def unit_ty() -> Ty:
    return Ty("Unit")
