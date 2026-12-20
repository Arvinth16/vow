"""`vow verify`: the one command an agent runs before saying "done".

Stages: check (types, effects, totality) -> prove (z3) -> confirm counterexamples by running them
-> property tests from contracts -> mutation audit of contract strength -> lock comparison.
Produces a receipt (human text or JSON) and a verdict: PASS, WARN or FAIL.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import z3

from . import syntax as A
from .audit import audit_all
from .lock import compare as compare_lock
from .pipeline import Compiled, compile_file, load_module, unload
from .proptest import _Timeout, run_tests, show_inputs, test_all, time_limit
from .prover import Prover, State, prove
from .runtime import PreconditionError, VowContractError
from .symvals import make_solver


@dataclass
class Receipt:
    path: str
    verdict: str = "PASS"
    diagnostics: list[dict] = field(default_factory=list)
    obligations: list[dict] = field(default_factory=list)
    tests: list[dict] = field(default_factory=list)
    unit_tests: list[dict] = field(default_factory=list)
    audit: list[dict] = field(default_factory=list)
    vacuous: list[dict] = field(default_factory=list)
    complete: list[str] = field(default_factory=list)
    contract_changes: list[dict] = field(default_factory=list)
    lock_present: bool = False
    seconds: float = 0.0
    reasons: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return dict(self.__dict__)


def confirm(mod, fn: str, ob: dict) -> Optional[bool]:
    """Run a solver counterexample through the compiled code. True = reproduced."""
    cex = ob.get("cex") or {}
    meta = mod.__vow_meta__[fn]
    if (not cex and meta["params"]) or any(v is None for v in cex.values()):
        return None
    f = meta["fn"]
    try:
        with time_limit(2.0):
            f(*cex.values())
    except _Timeout:
        return None
    except PreconditionError as e:
        return False if e.obligation.startswith(f"{fn}:") else True
    except VowContractError:
        return True
    except Exception:  # noqa: BLE001
        return True
    return False


def vacuous_ensures(c: Compiled) -> list[dict]:
    """An ensures that every possible result satisfies promises nothing."""
    out = []
    r = c.result
    assert r is not None
    p = Prover(r)
    for fn in r.program.fns():
        if not fn.ensures or fn.body is None or str(fn.ret) == "Unit":
            continue
        try:
            p.types.tparams, p.types.tsubst = set(fn.tparams), {}
            env, tys, facts = {}, {}, []
            for prm in fn.params:
                t = p.types.ref(prm.type)
                v, f = p.types.fresh(t, prm.name)
                env[prm.name], tys[prm.name] = v, t
                facts += f
            st = State(env, tys, tuple(facts))
            reqs = [p.eval_bool(st, q, check=False) for q in fn.requires]
            if reqs:
                s = make_solver(2000)
                s.add(*facts, *reqs)
                if s.check() == z3.unsat:
                    from .pretty import expr as show
                    q = fn.requires[0]
                    out.append({"fn": fn.name, "line": q.span.line, "clause": "requires",
                                "text": " && ".join(show(x) for x in fn.requires),
                                "message": "no input satisfies this requires, so the function can never be "
                                           "called and every ensures is vacuous"})
                    continue
            rt = p.types.ref(fn.ret)
            res, rf = p.types.fresh(rt, "result")
            env["result"], tys["result"] = res, rt
            st2 = State(env, tys, tuple(facts) + tuple(rf))
            for e in fn.ensures:
                s = make_solver(2000)
                s.add(*facts, *rf, *reqs, z3.Not(p.eval_bool(st2, e, check=False)))
                if s.check() == z3.unsat:
                    from .pretty import expr as show
                    out.append({"fn": fn.name, "line": e.span.line, "clause": "ensures", "text": show(e),
                                "message": "this ensures holds for every possible result: it promises "
                                           "nothing about what the function computes"})
        except Exception:  # noqa: BLE001 - outside the provable fragment: skip
            continue
    return out


def complete_contracts(c: Compiled) -> list[str]:
    """Functions whose contract determines the result uniquely (so surviving mutants that pass
    the tests are equivalent to the original)."""
    from .symvals import sym_eq
    out = []
    r = c.result
    assert r is not None
    p = Prover(r)
    for fn in r.program.fns():
        if not fn.ensures or fn.body is None or str(fn.ret) == "Unit" or fn.effects:
            continue
        try:
            p.types.tparams, p.types.tsubst = set(fn.tparams), {}
            env, tys, facts = {}, {}, []
            for prm in fn.params:
                t = p.types.ref(prm.type)
                v, f = p.types.fresh(t, prm.name)
                env[prm.name], tys[prm.name] = v, t
                facts += f
            st = State(env, tys, tuple(facts))
            reqs = [p.eval_bool(st, q, check=False) for q in fn.requires]
            rt = p.types.ref(fn.ret)
            ens = []
            results = []
            for tag in ("r1", "r2"):
                res, rf = p.types.fresh(rt, tag)
                results.append(res)
                facts += rf
                e2, t2 = dict(env), dict(tys)
                e2["result"], t2["result"] = res, rt
                s2 = State(e2, t2, tuple(facts))
                ens += [p.eval_bool(s2, e, check=False) for e in fn.ensures]
            s = make_solver(3000)
            s.add(*facts, *reqs, *ens, z3.Not(sym_eq(results[0], results[1])))
            if s.check() == z3.unsat:
                out.append(fn.name)
        except Exception:  # noqa: BLE001
            continue
    return out


def verify(path: str | Path, max_examples: int = 200, do_audit: bool = True, do_prove: bool = True,
           strict: bool = False, only: Optional[set[str]] = None) -> Receipt:
    t0 = time.time()
    rec = Receipt(str(path))
    c = compile_file(path)
    rec.diagnostics = [d.to_dict() for d in c.diags]
    errors = [d for d in c.diags if d.severity == "error"]
    warnings = [d for d in c.diags if d.severity == "warning"]
    if errors:
        rec.verdict = "FAIL"
        rec.reasons.append(f"{len(errors)} compile error(s)")
        rec.seconds = round(time.time() - t0, 2)
        return rec
    assert c.result is not None
    mod = load_module(c.python)
    try:
        if do_prove:
            for fp in prove(c.result, only):
                for o in fp.obligations:
                    d = o.to_dict()
                    d["fn"] = fp.fn
                    if o.status == "refuted":
                        d["confirmed"] = confirm(mod, fp.fn, d)
                        if d["confirmed"] is False:
                            d["status"] = "unknown"
                            d["reason"] = ("the solver's counterexample did not fail when run, so a loop "
                                           "invariant or a callee's ensures is probably too weak to prove "
                                           "this; strengthen it to get a proof")
                        elif d["confirmed"] is None:
                            d["status"] = "unknown"
                            d["reason"] = ("the solver found a possible counterexample that Vow cannot rebuild "
                                           "as Python values (e.g. a list of structs), so it was not run; it "
                                           "may come from a missing invariant or callee ensures. The property "
                                           "tests below check this obligation on real inputs")
                    rec.obligations.append(d)
            rec.vacuous = vacuous_ensures(c)
            rec.complete = complete_contracts(c)
        rec.tests = [t.to_dict() for t in test_all(c.result, mod, max_examples, only)]
        rec.unit_tests = run_tests(mod)
    finally:
        unload(mod)
    if do_audit:
        rec.audit = [a.to_dict() for a in audit_all(c.result.program, max(50, max_examples // 2), only)]
        for a in rec.audit:
            if a["fn"] in rec.complete and a["survivors"]:
                a["equivalent"] = a["survivors"]
                a["survivors"] = []
                a["note"] = ("contract is complete (it determines the result uniquely), so mutants that "
                             "pass every test are equivalent to the original")
    timed_out = {t["fn"] for t in rec.tests if t["status"] == "skip" and "timed out" in (t.get("reason") or "")}
    for a in rec.audit:
        if a["fn"] in timed_out:
            a["score"] = None
            a["note"] = "the function's own tests time out, so mutants that time out prove nothing"
    lock = compare_lock(Path(path), c.result)
    rec.lock_present = lock.present
    rec.contract_changes = [ch.to_dict() for ch in lock.changes if ch.kind != "added"]

    refuted = [o for o in rec.obligations if o["status"] == "refuted"]
    failed = [t for t in rec.tests if t["status"] == "fail"] + \
        [t for t in rec.unit_tests if t["status"] == "fail"]
    unsat = [t for t in rec.tests if t["status"] == "unsat"]
    weakened = [ch for ch in rec.contract_changes if ch["kind"] in ("weakened-ensures", "strengthened-requires",
                                                                     "removed")]
    survivors = sum(len(a["survivors"]) for a in rec.audit)
    unknown = [o for o in rec.obligations if o["status"] == "unknown"]
    never_returns = sorted({o["fn"] for o in rec.obligations if o["status"] == "unreached"
                            and o["kind"] == "ensures"})
    partial = sorted(d.name for d in c.result.program.fns() if d.partial)
    if refuted:
        rec.reasons.append(f"{len(refuted)} obligation(s) refuted by the solver")
    if failed:
        rec.reasons.append(f"{len(failed)} function(s) failed property tests or examples")
    if weakened:
        rec.reasons.append(f"{len(weakened)} contract(s) weakened since `vow lock` (needs human sign-off)")
    if refuted or failed or weakened:
        rec.verdict = "FAIL"
    else:
        soft = []
        if warnings:
            soft.append(f"{len(warnings)} warning(s)")
        if survivors:
            soft.append(f"{survivors} surviving mutant(s): contracts may be too weak")
        if rec.vacuous:
            soft.append(f"{len(rec.vacuous)} vacuous contract clause(s)")
        if unsat:
            soft.append(f"{len(unsat)} function(s) never tested (requires too strict to sample)")
        if timed_out:
            soft.append(f"{len(timed_out)} function(s) timed out in property tests (possible non-termination)")
        if never_returns:
            soft.append(f"{len(never_returns)} function(s) never reach an `ensures` "
                        f"({', '.join(never_returns)}): no path returns, or `requires` is unsatisfiable")
        if partial:
            soft.append(f"{len(partial)} partial function(s) ({', '.join(partial)}): termination not proved")
        if unknown:
            soft.append(f"{len(unknown)} obligation(s) unproved (checked by tests and at run time)")
        other_changes = [ch for ch in rec.contract_changes if ch not in weakened]
        if other_changes:
            soft.append(f"{len(other_changes)} contract change(s) since lock")
        if soft:
            rec.reasons += soft
            blocking = bool(warnings or survivors or rec.vacuous or unsat or other_changes or timed_out
                            or never_returns or partial)
            rec.verdict = "FAIL" if strict and blocking else "WARN"
    rec.seconds = round(time.time() - t0, 2)
    return rec


def render(rec: Receipt) -> str:
    lines = [f"vow verify {rec.path}"]
    for d in rec.diagnostics:
        lines.append(f"  {d['severity']}[{d['code']}] {d['line']}:{d['col']} {d['message']}")
        if d.get("fix"):
            lines.append(f"      fix: {d['fix']}")
        for k, v in (d.get("context") or {}).items():
            lines.append(f"      {k}: {v}")
    fns: dict[str, dict] = {}
    for o in rec.obligations:
        f = fns.setdefault(o["fn"], {"proved": 0, "total": 0, "bad": []})
        f["total"] += 1
        if o["status"] == "proved":
            f["proved"] += 1
        elif o["status"] in ("refuted", "unknown"):
            f["bad"].append(o)
    tests = {t["fn"]: t for t in rec.tests}
    audits = {a["fn"]: a for a in rec.audit}
    names = list(dict.fromkeys(list(fns) + list(tests) + list(audits)))
    for n in names:
        parts = []
        if n in fns:
            parts.append(f"proved {fns[n]['proved']}/{fns[n]['total']}")
        if n in tests:
            t = tests[n]
            if t["status"] == "pass":
                parts.append(f"tests pass ({t['valid_inputs']} inputs, {t['examples_run']} examples)")
            elif t["status"] == "skip":
                parts.append(f"tests skipped ({t['reason']})")
            else:
                parts.append(f"tests {t['status'].upper()}")
        if n in audits and audits[n]["score"] is not None:
            eq = len(audits[n].get("equivalent", []))
            real = audits[n]["total"] - eq
            killed = round(100 * (real - len(audits[n]["survivors"])) / real) if real else 100
            parts.append(f"audit {killed}% of {real} mutant{'' if real == 1 else 's'} killed" + (f" ({eq} equivalent)" if eq else ""))
        if n in rec.complete:
            parts.append("contract complete")
        lines.append(f"  {n}: " + ", ".join(parts))
        for o in fns.get(n, {}).get("bad", []):
            tag = "REFUTED" if o["status"] == "refuted" else "unproved"
            lines.append(f"      {tag} [{o['id']}] line {o['line']}: {o['text']}")
            if o.get("cex") and o["status"] == "refuted":
                conf = {True: " (confirmed by running it)", None: ""}.get(o.get("confirmed"), "")
                lines.append(f"        counterexample: {show_inputs(o['cex'])}{conf}")
            elif o.get("reason"):
                lines.append(f"        {o['reason']}")
        t = tests.get(n)
        if t and t.get("failure"):
            fl = t["failure"]
            lines.append(f"      TEST FAILURE [{fl['obligation']}] {fl['message']}")
            lines.append("        minimal input: {" + ", ".join(f"{k}: {v}" for k, v in fl["input"].items()) + "}")
        for ef in (t or {}).get("example_failures", []):
            lines.append(f"      EXAMPLE FAILED: {ef['example']} ({ef['error']})")
        if t and t["status"] == "unsat":
            lines.append(f"      {t['reason']}")
        for s in audits.get(n, {}).get("survivors", [])[:8]:
            lines.append(f"      survivor {s['line']}:{s['col']}: {s['description']} still meets the contract")
    for ut in rec.unit_tests:
        lines.append(f"  test \"{ut['test']}\": {ut['status'].upper()}" + (f" ({ut['error']})" if ut.get("error") else ""))
    for v in rec.vacuous:
        lines.append(f"  VACUOUS {v['fn']} line {v['line']}: {v['clause']} `{v['text']}`: {v['message']}")
    for ch in rec.contract_changes:
        lines.append(f"  CONTRACT {ch['kind'].upper()} {ch['fn']}: {ch['detail']}")
        if ch.get("example"):
            lines.append(f"      example: {ch['example']}")
    if not rec.lock_present and rec.verdict != "FAIL":
        lines.append("  note: no lock file; run `vow lock` once the contracts express the intent")
    lines.append(f"VERDICT: {rec.verdict}" + (f" ({'; '.join(rec.reasons)})" if rec.reasons else "")
                 + f" in {rec.seconds}s")
    return "\n".join(lines)
