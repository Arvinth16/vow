"""`vow port FILE.py`: load a Python module, then test and mutation-audit every `@contract` function.

The audit plants small bugs in the function's source (flipped comparisons, swapped operators, off-by-one
constants, `and`/`or` swaps, negated conditions), re-runs the property tests and examples against the
*unchanged* contract, and lists every planted bug that still passes. A survivor means the contract does
not pin the behaviour down; strengthen the `ensures` or add an example.
"""
from __future__ import annotations

import ast
import copy
import hashlib
import importlib.util
import inspect
import json
import sys
import textwrap
import time
import types
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from .port import Spec, contract, test_spec

CMP_FLIP = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Eq: ast.NotEq,
            ast.NotEq: ast.Eq}
BIN_SWAP = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Add, ast.FloorDiv: ast.Mult, ast.Mod: ast.FloorDiv,
            ast.Div: ast.Mult}
OP_TEXT = {ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=", ast.Eq: "==", ast.NotEq: "!=", ast.Add: "+",
           ast.Sub: "-", ast.Mult: "*", ast.FloorDiv: "//", ast.Mod: "%", ast.Div: "/"}


def load(path: Path) -> types.ModuleType:
    name = f"vow_port_{hashlib.sha1(str(path.resolve()).encode()).hexdigest()[:10]}"
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
    sys.modules[name] = mod
    sys.path.insert(0, str(path.resolve().parent))
    try:
        spec.loader.exec_module(mod)  # type: ignore[union-attr]
    finally:
        sys.path.pop(0)
    return mod


def contracted(mod: types.ModuleType) -> list[tuple[Spec, object]]:
    out = []
    for v in vars(mod).values():
        spec = getattr(v, "__vow_port__", None)
        if isinstance(spec, Spec) and getattr(spec.fn, "__module__", None) == mod.__name__:
            out.append((spec, v))
    return out


def mutants(fn_src: str) -> list[tuple[str, int, ast.Module]]:
    """(description, line, mutated module AST) for every planted bug in the function's body."""
    tree = ast.parse(fn_src)
    fdef = tree.body[0]
    assert isinstance(fdef, (ast.FunctionDef, ast.AsyncFunctionDef))
    fdef.decorator_list = []
    ann = {a.arg: ast.unparse(a.annotation) for a in fdef.args.args if a.annotation is not None}
    sites = [n for stmt in fdef.body for n in ast.walk(stmt)]
    out = []
    for k, node in enumerate(sites):
        variants = []
        if isinstance(node, ast.Compare) and len(node.ops) == 1 and type(node.ops[0]) in CMP_FLIP:
            a, b = type(node.ops[0]), CMP_FLIP[type(node.ops[0])]
            variants.append((f"`{OP_TEXT[a]}` -> `{OP_TEXT[b]}`", lambda n, b=b: setattr(n, "ops", [b()])))
        elif isinstance(node, ast.BinOp) and type(node.op) in BIN_SWAP:
            a, b = type(node.op), BIN_SWAP[type(node.op)]
            variants.append((f"`{OP_TEXT[a]}` -> `{OP_TEXT[b]}`", lambda n, b=b: setattr(n, "op", b())))
        elif isinstance(node, ast.BoolOp):
            other = ast.Or if isinstance(node.op, ast.And) else ast.And
            variants.append((f"`{'and' if other is ast.Or else 'or'}` -> `{'or' if other is ast.Or else 'and'}`",
                             lambda n, o=other: setattr(n, "op", o())))
        elif isinstance(node, ast.Constant) and type(node.value) is int:
            v = node.value
            for nv in (v + 1, v - 1):
                variants.append((f"`{v}` -> `{nv}`", lambda n, nv=nv: setattr(n, "value", nv)))
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load) and node.id in ann:
            for other, t in ann.items():          # use another parameter of the same type
                if other != node.id and t == ann[node.id]:
                    variants.append((f"`{node.id}` -> `{other}`", lambda n, o=other: setattr(n, "id", o)))
        elif isinstance(node, (ast.If, ast.While)) or isinstance(node, ast.IfExp):
            variants.append(("negated condition", lambda n: setattr(n, "test", ast.UnaryOp(ast.Not(), n.test))))
        for desc, apply in variants:
            t2 = copy.deepcopy(tree)
            f2 = t2.body[0]
            target = [n for stmt in f2.body for n in ast.walk(stmt)][k]
            apply(target)
            ast.fix_missing_locations(t2)
            out.append((desc, getattr(node, "lineno", 0), t2))
    return out


@dataclass
class PortAudit:
    fn: str
    total: int = 0
    killed: int = 0
    survivors: list = field(default_factory=list)

    @property
    def score(self) -> Optional[float]:
        return self.killed / self.total if self.total else None


def audit_spec(spec: Spec, mod: types.ModuleType, max_examples: int = 60, max_mutants: int = 80) -> PortAudit:
    rep = PortAudit(spec.name)
    try:
        src = textwrap.dedent(inspect.getsource(spec.fn))
        first_line = inspect.getsourcelines(spec.fn)[1]
    except (OSError, TypeError):
        return rep
    for desc, line, tree in mutants(src)[:max_mutants]:
        g = dict(vars(mod))
        try:
            exec(compile(tree, f"<mutant of {spec.name}>", "exec"), g)  # noqa: S102 - the module's own code
        except Exception:  # noqa: BLE001
            continue
        raw = g[spec.fn.__name__]
        wrapped = contract(spec.requires, spec.ensures, spec.examples)(raw)
        g[spec.name] = wrapped
        r = test_spec(Spec(spec.name, spec.requires, spec.ensures, spec.examples, spec.params, raw), wrapped, g,
                      max_examples=max_examples, timeout_s=5.0)
        if r.status == "skip" and "satisf" in r.reason:
            continue          # the mutant made every input invalid: not a real test of the contract
        rep.total += 1
        if r.status == "fail" or (r.status == "skip" and "timed out" in r.reason):
            rep.killed += 1
        else:
            rep.survivors.append({"line": first_line + line - 1, "description": desc})
    return rep


# ---------------------------------------------------------------- lock: contracts may not silently weaken

def lock_path(path: Path) -> Path:
    return path.with_name(path.name + ".vow.lock")


def lock_data(specs: list[Spec]) -> dict:
    return {s.name: {"requires": s.requires, "ensures": s.ensures} for s in specs}


def lock_changes(path: Path, specs: list[Spec]) -> list[str]:
    lp = lock_path(path)
    if not lp.exists():
        return []
    old = json.loads(lp.read_text(encoding="utf-8"))
    out = []
    for s in specs:
        o = old.get(s.name)
        if o is None:
            continue
        dropped = [e for e in o["ensures"] if e not in s.ensures]
        added = [r for r in s.requires if r not in o["requires"]]
        if dropped:
            out.append(f"{s.name}: ensures removed or edited since the lock: {dropped}")
        if added:
            out.append(f"{s.name}: requires added or edited since the lock: {added}")
    for name in old:
        if name not in {s.name for s in specs}:
            out.append(f"{name}: contract removed since the lock")
    return out


# ---------------------------------------------------------------- the receipt

def port(path: Path, max_examples: int = 200, audit: bool = True, strict: bool = False,
         timeout_s: float = 20.0) -> dict:
    t0 = time.time()
    mod = load(path)
    items = contracted(mod)
    fns = []
    reasons = []
    for spec, wrapped in items:
        t = test_spec(spec, wrapped, vars(mod), max_examples, timeout_s=timeout_s)
        a = audit_spec(spec, mod) if audit and t.status == "pass" else None
        fns.append({"fn": spec.name, "test": t.__dict__, "audit": None if a is None else
                    {"total": a.total, "killed": a.killed, "survivors": a.survivors}})
    fails = [f["fn"] for f in fns if f["test"]["status"] == "fail"]
    skips = [f["fn"] for f in fns if f["test"]["status"] == "skip"]
    survivors = sum(len(f["audit"]["survivors"]) for f in fns if f["audit"])
    changes = lock_changes(path, [s for s, _ in items])
    if fails:
        reasons.append(f"{len(fails)} function(s) failed property tests or examples")
    if changes:
        reasons.append(f"{len(changes)} contract(s) weakened or removed since the lock")
    soft = []
    if survivors:
        soft.append(f"{survivors} surviving mutant(s): contracts may be too weak")
    if skips:
        soft.append(f"{len(skips)} function(s) not tested")
    if not items:
        soft.append("no @contract functions found")
    verdict = "FAIL" if reasons or (strict and soft) else ("WARN" if soft else "PASS")
    return {"file": str(path), "verdict": verdict, "reasons": reasons + soft, "functions": fns,
            "lock_changes": changes, "seconds": round(time.time() - t0, 2)}


def render(rec: dict) -> str:
    lines = [f"vow port {rec['file']}"]
    for f in rec["functions"]:
        t, a = f["test"], f["audit"]
        parts = []
        if t["status"] == "pass":
            parts.append(f"tests pass ({t['valid_inputs']} inputs, {t['examples_run']} examples)")
        elif t["status"] == "skip":
            parts.append(f"tests skipped ({t['reason']})")
        else:
            parts.append("tests FAIL")
        if a and a["total"]:
            parts.append(f"audit {round(100 * a['killed'] / a['total'])}% of {a['total']} mutant"
                         f"{'' if a['total'] == 1 else 's'} killed")
        lines.append(f"  {f['fn']}: " + ", ".join(parts))
        if t.get("failure"):
            fl = t["failure"]
            lines.append(f"      TEST FAILURE {fl['kind']}: {fl['message']}")
            lines.append("        minimal input: {" + ", ".join(f"{k}: {v}" for k, v in fl["input"].items()) + "}")
        for ef in t.get("example_failures", []):
            lines.append(f"      EXAMPLE FAILED: {ef['example']} ({ef['error']})")
        for s in (a or {}).get("survivors", [])[:8]:
            lines.append(f"      survivor line {s['line']}: {s['description']} still meets the contract")
    for c in rec["lock_changes"]:
        lines.append(f"  LOCK: {c}")
    tail = f" ({'; '.join(rec['reasons'])})" if rec["reasons"] else ""
    lines.append(f"VERDICT: {rec['verdict']}{tail} in {rec['seconds']}s")
    return "\n".join(lines)
