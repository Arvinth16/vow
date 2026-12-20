"""`vow audit`: is the contract strong enough to catch bugs?

Vow plants small bugs (mutants) in each function body, e.g. `<` -> `<=`, `+` -> `-`, `n` -> `n + 1`,
a negated `if`. Each mutant is compiled and property-tested against the *unchanged* contract and
examples. A mutant that survives is a wrong program the contract allows: the agent must
strengthen `ensures` or add an `example` that kills it (or argue the mutant is equivalent).
This is Rattle's "break the body on purpose and check that the build refuses it", automated.
"""
from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Callable, Iterator, Optional

from . import syntax as A
from .pipeline import compile_program, load_module, unload
from .pretty import expr as show
from .proptest import run_tests, test_function

SWAPS = {"+": ["-"], "-": ["+"], "*": ["+"], "/": ["*"], "%": ["/"],
         "<": ["<=", ">"], "<=": ["<", ">="], ">": [">=", "<"], ">=": [">", "<="],
         "==": ["!="], "!=": ["=="], "&&": ["||"], "||": ["&&"]}


@dataclass
class Mutant:
    fn: str
    line: int
    col: int
    description: str
    status: str = ""          # killed | survived | invalid | timeout
    killed_by: str = ""


@dataclass
class AuditReport:
    fn: str
    mutants: list[Mutant] = field(default_factory=list)

    @property
    def valid(self) -> list[Mutant]:
        return [m for m in self.mutants if m.status != "invalid"]

    @property
    def score(self) -> Optional[float]:
        v = self.valid
        if not v:
            return None
        return sum(1 for m in v if m.status in ("killed", "timeout")) / len(v)

    def to_dict(self) -> dict:
        return {"fn": self.fn, "score": self.score, "total": len(self.valid),
                "survivors": [m.__dict__ for m in self.valid if m.status == "survived"]}


Site = tuple[object, str, Optional[int], Callable[[object], object], str, A.Span]


def _children(node: object) -> Iterator[tuple[object, str, Optional[int], object]]:
    if not hasattr(node, "__dataclass_fields__"):
        return
    for fname in node.__dataclass_fields__:
        if fname == "span":
            continue
        val = getattr(node, fname)
        if isinstance(val, list):
            for i, v in enumerate(val):
                yield node, fname, i, v
        elif hasattr(val, "__dataclass_fields__"):
            yield node, fname, None, val


SKIP_FIELDS = {"invariants", "decreases"}   # contracts inside loops are not mutated


def sites(body: A.Block, name_types: Optional[dict[str, str]] = None) -> list[Site]:
    out: list[Site] = []
    name_types = name_types or {}
    by_type: dict[str, list[str]] = {}
    for n, t in sorted(name_types.items()):
        by_type.setdefault(t, []).append(n)

    def visit(parent: object, fname: str, idx: Optional[int], node: object) -> None:
        if fname in SKIP_FIELDS:
            return
        if isinstance(node, A.Binary):
            for new_op in SWAPS.get(node.op, []):
                out.append((parent, fname, idx, lambda n, op=new_op: A.Binary(op, n.left, n.right, n.span),
                            f"`{show(node)}` -> `{show(A.Binary(new_op, node.left, node.right, node.span))}`",
                            node.span))
        elif isinstance(node, A.IntLit):
            for d in (1, -1):
                out.append((parent, fname, idx, lambda n, d=d: A.IntLit(n.value + d, n.span),
                            f"`{node.value}` -> `{node.value + d}`", node.span))
        elif isinstance(node, A.BoolLit):
            out.append((parent, fname, idx, lambda n: A.BoolLit(not n.value, n.span),
                        f"`{show(node)}` -> `{show(A.BoolLit(not node.value, node.span))}`", node.span))
        elif isinstance(node, A.Unary) and node.op == "!":
            out.append((parent, fname, idx, lambda n: n.operand,
                        f"`{show(node)}` -> `{show(node.operand)}`", node.span))
        elif isinstance(node, A.Name) and node.id in name_types and fname not in ("func",):
            alts = [n for n in by_type.get(name_types[node.id], []) if n != node.id][:3]
            for alt in alts:
                out.append((parent, fname, idx, lambda n, alt=alt: A.Name(alt, n.span),
                            f"`{node.id}` -> `{alt}`", node.span))
        elif isinstance(node, A.Unary) and node.op == "-":
            out.append((parent, fname, idx, lambda n: n.operand,
                        f"`{show(node)}` -> `{show(node.operand)}`", node.span))
        if isinstance(node, A.IfExpr):
            out.append((node, "cond", None, lambda n: A.Unary("!", n, n.span),
                        f"`if {show(node.cond)}` -> `if !({show(node.cond)})`", node.span))
        if isinstance(node, A.While):
            # skip mutating the loop condition's invariants/decreases but do mutate cond/body
            pass
        for p, f, i, child in _children(node):
            visit(p, f, i, child)

    for i, s in enumerate(body.stmts):
        visit(body, "stmts", i, s)
    return out


def _locate(prog: A.Program, fn_name: str) -> int:
    for i, it in enumerate(prog.items):
        if isinstance(it, A.FnDecl) and it.name == fn_name:
            return i
    raise KeyError(fn_name)


def _apply(prog: A.Program, fn_name: str, site_index: int,
           name_types: Optional[dict[str, str]] = None) -> Optional[A.Program]:
    """Deep-copy the function, find the same site in the copy, and replace it."""
    idx = _locate(prog, fn_name)
    fn_copy = copy.deepcopy(prog.items[idx])
    assert isinstance(fn_copy, A.FnDecl) and fn_copy.body is not None
    s = sites(fn_copy.body, name_types)
    if site_index >= len(s):
        return None
    parent, fname, i, make, _, _ = s[site_index]
    cur = getattr(parent, fname)
    if i is None:
        setattr(parent, fname, make(cur))
    else:
        cur[i] = make(cur[i])
    items = list(prog.items)
    items[idx] = fn_copy
    return A.Program(items, prog.source, prog.path)


def _name_types(prog: A.Program, fn: A.FnDecl) -> dict[str, str]:
    """Variable name -> type, for same-type variable swaps (names are unique: no shadowing)."""
    from .checker import check
    r = check(prog)
    out: dict[str, str] = {}

    def walk(node: object) -> None:
        if isinstance(node, A.Name) and id(node) in r.types and node.id not in r.consts:
            t = str(r.types[id(node)])
            if t in ("Int", "Nat", "Bool", "Str", "Float") or t.startswith(("List", "Option")):
                out[node.id] = "Int" if t == "Nat" else t
        for _, _, _, child in _children(node):
            walk(child)
    for p in fn.params:
        pass
    if fn.body is not None:
        walk(fn.body)
    return out


def _callers(prog: A.Program, fn_name: str) -> list[str]:
    """Pure functions that call fn_name directly or indirectly (their tests can kill its mutants)."""
    from .checker import call_graph
    fns = {f.name: f for f in prog.fns() if f.body is not None}
    graph = call_graph(fns)
    out, frontier = [], {fn_name}
    while frontier:
        nxt = {c for c, callees in graph.items() if callees & frontier and c not in out and c != fn_name}
        nxt = {c for c in nxt if not fns[c].effects and c != "main"}
        out += sorted(nxt)
        frontier = nxt
    return out


def audit_function(prog: A.Program, fn_name: str, max_examples: int = 100,
                   max_mutants: int = 150) -> AuditReport:
    fn = prog.items[_locate(prog, fn_name)]
    assert isinstance(fn, A.FnDecl)
    rep = AuditReport(fn_name)
    if fn.body is None or fn.effects:
        return rep
    name_types = _name_types(prog, fn)
    callers = _callers(prog, fn_name)
    all_sites = sites(fn.body, name_types)
    for k, (_, _, _, _, desc, span) in enumerate(all_sites[:max_mutants]):
        m = Mutant(fn_name, span.line, span.col, desc)
        rep.mutants.append(m)
        mprog = _apply(prog, fn_name, k, name_types)
        if mprog is None:
            m.status = "invalid"
            continue
        comp = compile_program(mprog)
        if not comp.ok:
            m.status = "invalid"
            continue
        try:
            mod = load_module(comp.python)
        except Exception:  # noqa: BLE001
            m.status = "invalid"
            continue
        try:
            tr = test_function(comp.result, mod, fn_name, max_examples=max_examples, timeout_s=5.0)
            unit_fail = next((t for t in run_tests(mod) if t["status"] == "fail"), None)
            caller_fail = None
            if tr.status != "fail" and unit_fail is None:
                for caller in callers:
                    cr = test_function(comp.result, mod, caller, max_examples=max(20, max_examples // 2),
                                       timeout_s=5.0)
                    if cr.status == "fail":
                        caller_fail = caller
                        break
        finally:
            unload(mod)
        if unit_fail is not None and tr.status != "fail":
            m.status, m.killed_by = "killed", f"test \"{unit_fail['test']}\""
        elif caller_fail is not None:
            m.status, m.killed_by = "killed", f"contract or examples of caller `{caller_fail}`"
        elif tr.status == "fail":
            m.status = "killed"
            if tr.example_failures:
                m.killed_by = f"example: {tr.example_failures[0]['example']}"
            elif tr.failure:
                m.killed_by = f"{tr.failure['kind']} ({tr.failure['obligation']})"
        elif tr.status == "skip" and "timed out" in tr.reason:
            m.status = "timeout"
            m.killed_by = "hang"
        elif tr.status == "unsat":
            m.status = "invalid"
        else:
            m.status = "survived"
    return rep


def audit_all(prog: A.Program, max_examples: int = 100, only: Optional[set[str]] = None) -> list[AuditReport]:
    out = []
    for it in prog.items:
        if isinstance(it, A.FnDecl) and it.body is not None and not it.effects and it.name != "main" \
                and not it.module:
            if only and it.name not in only:
                continue
            out.append(audit_function(prog, it.name, max_examples))
    return out
