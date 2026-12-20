"""The `vow` command line."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from . import __version__
from .diagnostics import CATALOGUE, explain


def _receipt(args, **kw) -> int:
    from .verify import render, verify
    rec = verify(args.file, max_examples=args.examples, strict=getattr(args, "strict", False), **kw)
    print(json.dumps(rec.to_dict(), indent=2, default=str) if args.json else render(rec))
    return {"PASS": 0, "WARN": 0, "FAIL": 1}[rec.verdict]


def cmd_check(args) -> int:
    from .pipeline import compile_file
    c = compile_file(args.file)
    if args.json:
        print(json.dumps({"ok": c.ok, "diagnostics": [d.to_dict() for d in c.diags],
                          "obligations": [o.to_dict() for o in (c.result.obligations if c.result else [])]},
                         indent=2))
    else:
        for d in c.diags:
            print(d.human(args.file))
        n = len(c.result.obligations) if c.result else 0
        print(f"{'ok' if c.ok else 'FAILED'}: {sum(d.severity == 'error' for d in c.diags)} error(s), "
              f"{sum(d.severity == 'warning' for d in c.diags)} warning(s), {n} proof obligation(s)")
    return 0 if c.ok else 1


def cmd_prove(args) -> int:
    from .pipeline import compile_file
    from .prover import prove
    c = compile_file(args.file)
    if not c.ok:
        for d in c.diags:
            print(d.human(args.file))
        return 1
    from .pipeline import load_module, unload
    from .verify import confirm
    proofs = prove(c.result)  # type: ignore[arg-type]
    mod = load_module(c.python)
    try:
        for p in proofs:
            for o in p.obligations:
                if o.status == "refuted":
                    ok = confirm(mod, p.fn, o.to_dict())
                    if ok is False:
                        o.status = "unknown"
                        o.reason = "solver counterexample did not reproduce; strengthen a loop invariant or callee ensures"
                    elif ok:
                        o.reason = "confirmed by running the counterexample"
    finally:
        unload(mod)
    if args.json:
        print(json.dumps([{"fn": p.fn, "unsupported": p.unsupported,
                           "obligations": [o.to_dict() for o in p.obligations]} for p in proofs], indent=2))
        return 0
    bad = 0
    for p in proofs:
        done = sum(o.status == "proved" for o in p.obligations)
        print(f"{p.fn}: proved {done}/{len(p.obligations)}" + (f" ({p.unsupported})" if p.unsupported else ""))
        for o in p.obligations:
            if o.status != "proved":
                bad += o.status == "refuted"
                extra = f"  counterexample={o.cex} ({o.reason})" if o.status == "refuted" and o.cex else \
                    (f"  ({o.reason})" if o.reason else "")
                print(f"  {o.status:9} [{o.id}] line {o.line}: {o.text}{extra}")
    return 1 if bad else 0


def cmd_test(args) -> int:
    return _receipt(args, do_audit=False, do_prove=False)


def cmd_audit(args) -> int:
    from .audit import audit_all
    from .pipeline import parse_program
    prog, diags = parse_program(Path(args.file).read_text(encoding="utf-8"), args.file)
    if prog is None:
        for d in diags:
            print(d.human(args.file), file=sys.stderr)
        return 1
    reps = audit_all(prog, args.examples)
    if args.json:
        print(json.dumps([r.to_dict() for r in reps], indent=2))
        return 0
    for r in reps:
        d = r.to_dict()
        score = "n/a" if d["score"] is None else f"{round(100 * d['score'])}%"
        print(f"{d['fn']}: {score} of {d['total']} mutants killed")
        for s in d["survivors"]:
            print(f"  survivor line {s['line']}: {s['description']}")
    return 0


def cmd_verify(args) -> int:
    return _receipt(args)


def cmd_build(args) -> int:
    from .codegen_py import generate
    from .pipeline import compile_file
    c = compile_file(args.file)
    if not c.ok:
        for d in c.diags:
            print(d.human(args.file), file=sys.stderr)
        return 1
    runtime_src = None
    if args.standalone:
        runtime_src = (Path(__file__).parent / "runtime.py").read_text(encoding="utf-8")
    code = generate(c.result, runtime_src)  # type: ignore[arg-type]
    out = Path(args.output) if args.output else Path(args.file).with_suffix(".py")
    out.write_text(code, encoding="utf-8")
    print(f"wrote {out}")
    return 0


def cmd_run(args) -> int:
    from .pipeline import compile_file
    c = compile_file(args.file)
    if not c.ok:
        for d in c.diags:
            print(d.human(args.file), file=sys.stderr)
        return 1
    if "main" not in c.result.fns:  # type: ignore[union-attr]
        print("no `fn main() -> Unit` to run", file=sys.stderr)
        return 2
    env = dict(os.environ)
    src_root = str(Path(__file__).resolve().parent.parent)
    env["PYTHONPATH"] = src_root + os.pathsep + env.get("PYTHONPATH", "")
    return subprocess.call([sys.executable, "-c", c.python, *args.args], env=env)


def cmd_lock(args) -> int:
    from .lock import write_lock
    from .pipeline import compile_file
    c = compile_file(args.file)
    if not c.ok:
        for d in c.diags:
            print(d.human(args.file))
        return 1
    from .lock import compare
    weaker = [ch for ch in compare(Path(args.file), c.result).changes  # type: ignore[arg-type]
              if ch.kind in ("weakened-ensures", "strengthened-requires", "removed")]
    if weaker and not args.accept_weakening:
        print(f"refusing to re-lock {args.file}: {len(weaker)} contract(s) are weaker than the lock:")
        for ch in weaker:
            print(f"  {ch.kind} {ch.fn}: {ch.detail}")
        print("A weaker contract needs a human's sign-off. If a person has approved it, they run "
              "`vow lock --accept-weakening FILE`. An agent must not pass that flag itself.")
        return 1
    p = write_lock(Path(args.file), c.result.program)  # type: ignore[union-attr]
    print(f"locked {len(c.result.program.fns())} contract(s) in {p}")  # type: ignore[union-attr]
    return 0


def cmd_explain(args) -> int:
    if args.code == "all":
        for code, (title, _) in CATALOGUE.items():
            print(f"{code}  {title}")
        return 0
    text = explain(args.code)
    if text is None:
        print(f"unknown code {args.code}; `vow explain all` lists them", file=sys.stderr)
        return 2
    print(text)
    return 0


def cmd_reference(args) -> int:
    ref = Path(__file__).parent / "REFERENCE.md"
    print(ref.read_text(encoding="utf-8") if ref.exists() else "reference not bundled")
    return 0


def cmd_port(args) -> int:
    from .port_audit import contracted, load, lock_changes, lock_data, lock_path, port, render
    path = Path(args.file)
    if path.suffix != ".py":
        print("vow port checks Python files that use `from vow.port import contract`", file=sys.stderr)
        return 2
    if args.lock:
        specs = [s for s, _ in contracted(load(path))]
        changes = lock_changes(path, specs)
        if changes and not args.accept_weakening:
            for c in changes:
                print(f"refusing to re-lock: {c}", file=sys.stderr)
            print("a human must approve weaker contracts with --accept-weakening", file=sys.stderr)
            return 1
        lock_path(path).write_text(json.dumps(lock_data(specs), indent=2) + "\n", encoding="utf-8")
        print(f"locked {len(specs)} contract(s) in {lock_path(path)}")
        return 0
    rec = port(path, args.examples, audit=not args.no_audit, strict=args.strict, timeout_s=args.timeout)
    print(json.dumps(rec, indent=2) if args.json else render(rec))
    return 1 if rec["verdict"] == "FAIL" else 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="vow", description="Vow: a contract-first language for AI agents.")
    ap.add_argument("--version", action="version", version=f"vow {__version__}")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add(name: str, fn, help_: str, file: bool = True, examples: bool = False):
        p = sub.add_parser(name, help=help_)
        if file:
            p.add_argument("file")
        p.add_argument("--json", action="store_true", help="machine-readable output")
        if examples:
            p.add_argument("-n", "--examples", type=int, default=200, help="random inputs per function")
        p.set_defaults(fn=fn)
        return p

    add("check", cmd_check, "type, effect, totality and exhaustiveness checks")
    add("prove", cmd_prove, "prove proof obligations with z3")
    add("test", cmd_test, "property-test every contract", examples=True)
    add("audit", cmd_audit, "mutation-test the strength of contracts", examples=True)
    v = add("verify", cmd_verify, "check + prove + test + audit, with a receipt", examples=True)
    v.add_argument("--strict", action="store_true", help="warnings and surviving mutants fail")
    b = add("build", cmd_build, "compile to Python")
    b.add_argument("-o", "--output")
    b.add_argument("--standalone", action="store_true", help="inline the runtime (no vow dependency)")
    r = add("run", cmd_run, "compile and run main")
    r.add_argument("args", nargs="*")
    lk = add("lock", cmd_lock, "freeze contracts; verify then flags weakened contracts")
    lk.add_argument("--accept-weakening", action="store_true",
                    help="re-lock even though contracts got weaker (human sign-off only)")
    pt = add("port", cmd_port, "test and mutation-audit @contract functions in a Python file", examples=True)
    pt.add_argument("--strict", action="store_true", help="surviving mutants and untested functions fail")
    pt.add_argument("--no-audit", action="store_true", help="skip the mutation audit")
    pt.add_argument("--timeout", type=float, default=20.0, help="seconds of property testing per function")
    pt.add_argument("--lock", action="store_true", help="freeze the contracts; later runs flag weakening")
    pt.add_argument("--accept-weakening", action="store_true", help="with --lock: human sign-off only")
    e = add("explain", cmd_explain, "explain a diagnostic code (or `all`)", file=False)
    e.add_argument("code")
    add("reference", cmd_reference, "print the language reference", file=False)
    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
