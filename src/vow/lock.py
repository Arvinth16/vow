"""`vow lock`: freeze contracts, then catch an agent that weakens them to get a pass.

`vow lock app.vow` records the file's contracts in `app.vow.lock`. Later, `vow verify` compares:
for each changed function it asks z3 whether the new `ensures` allows a result the old one forbade
(weakened promise), or the new `requires` rejects an input the old one accepted (stronger demand).
Both are classic reward hacks; both need a human to sign off with `vow lock` again.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import z3

from . import syntax as A
from .checker import CheckResult
from .pretty import expr as show
from .symvals import make_solver

VERSION = 1


def contract_text(fn: A.FnDecl) -> str:
    parts = [f"fn {fn.name}({', '.join(f'{p.name}: {p.type}' for p in fn.params)}) -> {fn.ret}"]
    parts += [f"requires {show(r)}" for r in fn.requires]
    parts += [f"ensures {show(e)}" for e in fn.ensures]
    if fn.decreases is not None:
        parts.append(f"decreases {show(fn.decreases)}")
    if fn.effects:
        parts.append(f"effects [{', '.join(fn.effects)}]")
    if fn.partial:
        parts.append("partial")
    return "\n".join(parts)


def lock_path(src: Path) -> Path:
    return src.with_name(src.name + ".lock")


def write_lock(src: Path, prog: A.Program) -> Path:
    fns = {fn.name: {"contract": contract_text(fn),
                     "sha256": hashlib.sha256(contract_text(fn).encode()).hexdigest()}
           for fn in prog.fns()}
    data = {"version": VERSION, "source": prog.source, "functions": fns}
    p = lock_path(src)
    p.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return p


@dataclass
class ContractChange:
    fn: str
    kind: str                     # weakened-ensures | strengthened-requires | changed | removed | added
    detail: str
    example: Optional[dict] = None
    old: str = ""
    new: str = ""

    def to_dict(self) -> dict:
        return dict(self.__dict__)


@dataclass
class LockReport:
    present: bool
    changes: list[ContractChange] = field(default_factory=list)


def compare(src: Path, new: CheckResult) -> LockReport:
    p = lock_path(src)
    if not p.exists():
        return LockReport(False)
    data = json.loads(p.read_text(encoding="utf-8"))
    rep = LockReport(True)
    old_fns = data.get("functions", {})
    new_fns = {fn.name: fn for fn in new.program.fns()}
    old_r: Optional[CheckResult] = None
    for name, info in old_fns.items():
        if name not in new_fns:
            rep.changes.append(ContractChange(name, "removed", "function was removed", old=info["contract"]))
            continue
        now = contract_text(new_fns[name])
        if hashlib.sha256(now.encode()).hexdigest() == info["sha256"]:
            continue
        if old_r is None:
            old_r = _check_old(data.get("source", ""), str(src))
        rep.changes += _diff(name, info["contract"], now, old_r, new)
    for name in new_fns:
        if name not in old_fns:
            rep.changes.append(ContractChange(name, "added", "new function (not in the lock)",
                                              new=contract_text(new_fns[name])))
    return rep


def _check_old(source: str, path: str) -> Optional[CheckResult]:
    from .pipeline import compile_source
    c = compile_source(source, path)
    return c.result if c.result is not None and c.ok else None


def _diff(name: str, old_text: str, new_text: str, old_r: Optional[CheckResult],
          new_r: CheckResult) -> list[ContractChange]:
    base = ContractChange(name, "changed", "contract text changed; review it", old=old_text, new=new_text)
    if old_r is None or name not in old_r.fns:
        return [base]
    fo, fnew = old_r.fns[name], new_r.fns[name]
    if [(p.name, str(p.type)) for p in fo.params] != [(p.name, str(p.type)) for p in fnew.params] \
            or str(fo.ret) != str(fnew.ret) or fo.tparams != fnew.tparams:
        base.detail = "signature changed; review the contract by hand"
        return [base]
    try:
        return _semantic_diff(name, fo, fnew, old_r, new_r, old_text, new_text) or [base]
    except Exception as e:  # noqa: BLE001 - fall back to a textual change
        base.detail = f"contract text changed (could not compare semantically: {e})"
        return [base]


def _semantic_diff(name, fo, fnew, old_r, new_r, old_text, new_text) -> list[ContractChange]:
    from .prover import Prover, State
    from .symvals import to_python
    pn, po = Prover(new_r), Prover(old_r)
    pn.types.tparams, po.types.tparams = set(fnew.tparams), set(fo.tparams)
    env, tys, facts = {}, {}, []
    for p in fnew.params:
        t = pn.types.ref(p.type)
        v, f = pn.types.fresh(t, p.name)
        env[p.name], tys[p.name] = v, t
        facts += f
    st = State(env, tys, tuple(facts))
    req_new = z3.And(*[pn.eval_bool(st, r, check=False) for r in fnew.requires]) if fnew.requires else z3.BoolVal(True)
    req_old = z3.And(*[po.eval_bool(st, r, check=False) for r in fo.requires]) if fo.requires else z3.BoolVal(True)
    ret_t = pn.types.ref(fnew.ret)
    res, rf = pn.types.fresh(ret_t, "result")
    env2, tys2 = dict(env), dict(tys)
    env2["result"], tys2["result"] = res, ret_t
    st2 = State(env2, tys2, tuple(facts) + tuple(rf))
    ens_new = z3.And(*[pn.eval_bool(st2, e, check=False) for e in fnew.ensures]) if fnew.ensures else z3.BoolVal(True)
    ens_old = z3.And(*[po.eval_bool(st2, e, check=False) for e in fo.ensures]) if fo.ensures else z3.BoolVal(True)
    out: list[ContractChange] = []

    def model_of(s: z3.Solver, with_result: bool) -> dict:
        m = s.model()
        vals = {k: repr(to_python(m, v)) for k, v in env.items()}
        if with_result:
            vals["result"] = repr(to_python(m, res))
        return vals

    s = make_solver(3000)
    s.add(*facts, req_old, z3.Not(req_new))
    if s.check() == z3.sat:
        out.append(ContractChange(name, "strengthened-requires",
                                  "the new `requires` rejects inputs the locked contract accepted",
                                  model_of(s, False), old_text, new_text))
    s = make_solver(3000)
    s.add(*facts, *rf, req_old, req_new, ens_new, z3.Not(ens_old))
    if s.check() == z3.sat:
        out.append(ContractChange(name, "weakened-ensures",
                                  "the new `ensures` allows a result the locked contract forbade",
                                  model_of(s, True), old_text, new_text))
    if not out:
        out.append(ContractChange(name, "changed", "contract changed but is not weaker (same or stronger); "
                                  "re-lock to accept", None, old_text, new_text))
    return out
