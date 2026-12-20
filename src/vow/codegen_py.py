"""Compile a checked Vow program to readable, idiomatic Python.

Contracts become a decorator; proof obligations become run-time checks tagged with their
obligation ids (so a failure names the exact obligation); structs validate themselves.
"""
from __future__ import annotations

import keyword
from contextlib import contextmanager
from typing import Optional

from . import syntax as A
from .checker import CheckResult
from .pretty import expr as show
from .runtime import BUILTIN_ATTR
from .vtypes import T, Ty, TVar

RETURN = "<return>"
# Names the generated code itself relies on; user names that collide get a trailing underscore.
RESERVED = set(keyword.kwlist) | set(keyword.softkwlist) | {
    "all", "any", "isinstance", "tuple", "dataclass", "Some", "Ok", "Err", "NONE", "NoReturn",
    "Option", "Result"}


def py_name(n: str) -> str:
    return n + "_" if n in RESERVED or n.startswith("_") else n



def _docstring(text: str) -> str:
    """A Python string literal for a docstring: triple-quoted when that is safe, else repr()."""
    if '"""' in text or "\\" in text or text.endswith('"'):
        return repr(text)
    return '"""' + text + '"""'

class Gen:
    def __init__(self, r: CheckResult, standalone_runtime: Optional[str] = None):
        self.r = r
        self.out: list[str] = []
        self.ind = 0
        self.tmp = 0
        self.standalone = standalone_runtime
        self.fn: Optional[A.FnDecl] = None
        self.loop_epilogues: list = []   # emitters run before `continue` (invariants, measure)
        self.exit_via: Optional[str] = None   # contract object whose exit() every return goes through

    def ret(self, code: str) -> str:
        return f"return {self.exit_via}.exit({code}, _vtok)" if self.exit_via else f"return {code}"

    # ------------------------------------------------------------ emit helpers
    def emit(self, s: str) -> None:
        self.out.append("    " * self.ind + s)

    @contextmanager
    def block(self):
        start = len(self.out)
        self.ind += 1
        try:
            yield
        finally:
            if len(self.out) == start:
                self.emit("pass")
            self.ind -= 1

    def fresh(self, base: str = "t") -> str:
        self.tmp += 1
        return f"_{base}{self.tmp}"

    def ob(self, node: object, kind: str) -> str:
        for o in self.r.obl_by_node.get(id(node), []):
            if o.kind == kind:
                return o.id
        return f"{self.fn.name if self.fn else 'module'}:{kind}"

    # ------------------------------------------------------------ types
    def hint(self, t: T) -> str:
        if isinstance(t, TVar):
            return "object"
        m = {"Int": "int", "Float": "float", "Bool": "bool", "Str": "str", "Unit": "None", "Nat": "int",
             "Never": "NoReturn"}
        if t.name in m:
            return m[t.name]
        if t.name == "List":
            return f"tuple[{self.hint(t.args[0])}, ...]"
        if t.name == "Map":
            return f"dict[{self.hint(t.args[0])}, {self.hint(t.args[1])}]"
        if t.name in ("Option", "Result"):
            return f"{t.name}[{', '.join(self.hint(a) for a in t.args)}]"
        if t.name == "Fn":
            return "Callable"
        if t.name in self.r.structs or t.name in self.r.enums or t.name in self.r.refinements:
            return t.name
        return "object"     # a type parameter

    def ref_ty(self, tr: A.TypeRef) -> T:
        if tr.name in ("Int", "Float", "Bool", "Str", "Unit", "Nat"):
            return Ty(tr.name)
        return Ty(tr.name, tuple(self.ref_ty(a) for a in tr.args))

    def checker_for(self, t: T) -> Optional[str]:
        """A Python predicate that checks the refinements inside type t (None if nothing to check)."""
        if isinstance(t, TVar):
            return None
        if t.name == "Nat" or t.name in self.r.refinements:
            return f"_is_{t.name}"
        if t.name == "List":
            c = self.checker_for(t.args[0])
            return f"(lambda xs: all({c}(x) for x in xs))" if c else None
        if t.name == "Option":
            c = self.checker_for(t.args[0])
            return f"(lambda o: o is NONE or {c}(o.value))" if c else None
        if t.name == "Map":
            ck, cv = self.checker_for(t.args[0]), self.checker_for(t.args[1])
            if not ck and not cv:
                return None
            return (f"(lambda m: all(({ck or '(lambda _: True)'})(k) and "
                    f"({cv or '(lambda _: True)'})(v) for k, v in m.items()))")
        if t.name == "Result":
            ca, ce = self.checker_for(t.args[0]), self.checker_for(t.args[1])
            if not ca and not ce:
                return None
            return (f"(lambda r: ({ca or '(lambda _: True)'})(r.value) if isinstance(r, Ok) else "
                    f"({ce or '(lambda _: True)'})(r.error))")
        return None

    # ------------------------------------------------------------ program
    def program(self) -> str:
        p = self.r.program
        self.out = [_docstring(f"Generated by vow from {p.path}. Do not edit: change the .vow source and rebuild."),
                    "from __future__ import annotations", "", "from dataclasses import dataclass",
                    "from typing import NoReturn", "",
                    "import sys as _sys",
                    "if __name__ not in _sys.modules:  # loaded by exec, not import: dataclasses needs the module",
                    "    class _ModuleRef:",
                    "        pass",
                    "    _sys.modules[__name__] = _ModuleRef()",
                    "    _sys.modules[__name__].__dict__ = globals()", ""]
        if self.standalone:
            import hashlib
            rt_name = "vow_runtime_" + hashlib.sha256(self.standalone.encode()).hexdigest()[:12]
            self.out += ["# ---- vow runtime (inlined) ----", "import types as _types",
                         f"_rt = _sys.modules.get({rt_name!r})",
                         "if _rt is None:",
                         f"    _rt = _types.ModuleType({rt_name!r})",
                         "    _sys.modules[_rt.__name__] = _rt",
                         f"    exec(compile({self.standalone!r}, {rt_name!r}, 'exec'), _rt.__dict__)",
                         "Some, NONE, Ok, Err = _rt.Some, _rt.NONE, _rt.Ok, _rt.Err", ""]
        else:
            self.out += ["from vow import runtime as _rt", "from vow.runtime import NONE, Err, Ok, Some", ""]
        self.out += ["Option = Result = None  # type-hint names only", "",
                     "def _is_Nat(v):", "    return v >= 0", ""]
        for it in p.items:
            if isinstance(it, A.TypeDecl):
                self.typedecl(it)
        for it in p.items:
            if isinstance(it, A.StructDecl):
                self.struct(it)
            elif isinstance(it, A.EnumDecl):
                self.enum(it)
        for it in p.items:
            if isinstance(it, A.FnDecl):
                self.function(it)
        tests = []
        for k, it in enumerate([i for i in p.items if isinstance(i, A.TestDecl)], 1):
            self.fn = None
            self.emit(f"def _vow_test_{k}():")
            with self.block():
                self.block_into(it.body, None)
            self.emit("")
            tests.append(f"({it.name!r}, _vow_test_{k})")
        self.emit(f"__vow_tests__ = [{', '.join(tests)}]")
        self.emit("")
        for it in p.items:
            if isinstance(it, A.ConstDecl):
                self.fn = None
                self.emit(f"{py_name(it.name)} = {self.expr(it.value)}")
                self.emit("")
        self.meta()
        if "main" in self.r.fns and not self.r.fns["main"].module:
            ret = self.r.fns["main"].ret.name
            self.emit("")
            self.emit('if __name__ == "__main__":')
            self.emit("    import sys as _sys" if ret == "Int" else "    pass")
            self.emit("    _sys.exit(main())" if ret == "Int" else "    main()")
        return "\n".join(self.out) + "\n"

    def typedecl(self, td: A.TypeDecl) -> None:
        self.fn = None
        base = self.ref_ty(td.base)
        self.emit(f"{td.name} = {self.hint(base)}  # where {show(td.predicate)}")
        self.emit(f"def _is_{td.name}(self):")
        with self.block():
            parts = []
            bc = self.checker_for(base)
            if bc:
                parts.append(f"{bc}(self)")
            parts.append(self.expr(td.predicate))
            self.emit("return " + " and ".join(f"({x})" for x in parts))
        self.emit("")

    def field_checks(self, owner: str, fields: list[A.Param]) -> list[str]:
        out = []
        for f in fields:
            c = self.checker_for(self.ref_ty(f.type))
            if c:
                out.append(f'_rt.check({c}(self.{py_name(f.name)}), "{owner}.{f.name}", '
                           f'"field {f.name} must satisfy {f.type}", "refinement")')
        return out

    def struct(self, sd: A.StructDecl) -> None:
        self.fn = None
        self.emit("@dataclass(frozen=True)")
        self.emit(f"class {sd.name}:")
        with self.block():
            if sd.doc:
                self.emit(_docstring(sd.doc))
            for f in sd.fields:
                self.emit(f"{py_name(f.name)}: {self.hint(self.ref_ty(f.type))}")
            checks = self.field_checks(sd.name, sd.fields)
            if checks or sd.invariants:
                self.emit("")
                self.emit("def __post_init__(self):")
                with self.block():
                    for c in checks:
                        self.emit(c)
                    for i, inv in enumerate(sd.invariants, 1):
                        cond = self.expr(inv)
                        self.emit(f'_rt.check({cond}, "{sd.name}:invariant{i}", '
                                  f'{("invariant of " + sd.name + ": " + show(inv))!r}, "invariant")')
        self.emit("")

    def enum(self, ed: A.EnumDecl) -> None:
        self.fn = None
        self.emit(f"class {ed.name}:")
        with self.block():
            if ed.doc:
                self.emit(_docstring(ed.doc))
            self.emit("__slots__ = ()")
        self.emit("")
        for v in ed.variants:
            cls = f"{ed.name}_{v.name}"
            self.emit("@dataclass(frozen=True)")
            self.emit(f"class {cls}({ed.name}):")
            with self.block():
                for f in v.fields:
                    self.emit(f"{py_name(f.name)}: {self.hint(self.ref_ty(f.type))}")
                checks = self.field_checks(f"{ed.name}.{v.name}", v.fields)
                if checks:
                    self.emit("def __post_init__(self):")
                    with self.block():
                        for c in checks:
                            self.emit(c)
                self.emit("def __repr__(self):")
                with self.block():
                    if v.fields:
                        inner = ", ".join("{self." + py_name(f.name) + "!r}" for f in v.fields)
                        self.emit(f'return f"{ed.name}.{v.name}({inner})"')
                    else:
                        self.emit(f'return "{ed.name}.{v.name}"')
            self.emit("")
            if v.fields:
                self.emit(f"{ed.name}.{v.name} = {cls}")
            else:
                self.emit(f"{ed.name}.{v.name} = {cls}()")
            self.emit("")

    # ------------------------------------------------------------ functions
    def function(self, fn: A.FnDecl) -> None:
        self.fn = fn
        params = [py_name(p.name) for p in fn.params]
        plist = ", ".join(params)
        pre, post = [], []
        for i, r in enumerate(fn.requires, 1):
            name = f"_pre_{fn.name}_{i}"
            self.contract_fn(name, params, r)
            pre.append(f"({name}, {f'{fn.name}:requires{i}'!r}, {show(r)!r})")
        for i, e in enumerate(fn.ensures, 1):
            name = f"_post_{fn.name}_{i}"
            self.contract_fn(name, params + ["result"], e)
            post.append(f"({name}, {self.ob(e, 'ensures')!r}, {show(e)!r})")
        pchecks = []
        for i, p in enumerate(fn.params):
            c = self.checker_for(self.ref_ty(p.type))
            if c:
                pchecks.append(f"({i}, {c}, {f'{p.name}: {p.type}'!r})")
        rc = self.checker_for(self.ref_ty(fn.ret))
        measure = "None"
        if fn.decreases is not None and fn.name in self.r.recursive:
            mname = f"_measure_{fn.name}"
            self.contract_fn(mname, params, fn.decreases)
            key = "+".join(sorted(self.r.scc_of.get(fn.name, frozenset([fn.name]))))
            measure = f"({mname}, {f'{fn.name}:decreases'!r}, {key!r})"
        cname = f"_c_{fn.name}"
        self.emit(f"{cname} = _rt.Contract({fn.name!r},")
        self.emit(f"    pre=[{', '.join(pre)}],")
        self.emit(f"    post=[{', '.join(post)}],")
        self.emit(f"    params=[{', '.join(pchecks)}],")
        self.emit(f"    ret={f'({rc}, {str(fn.ret)!r})' if rc else 'None'},")
        self.emit(f"    measure={measure},")
        self.emit(f"    argnames={tuple(p.name for p in fn.params)!r})")
        sig = ", ".join(f"{py_name(p.name)}: {self.hint(self.ref_ty(p.type))}" for p in fn.params)
        self.emit(f"def {py_name(fn.name)}({sig}) -> {self.hint(self.ref_ty(fn.ret))}:")
        with self.block():
            doc = [fn.doc] if fn.doc else []
            doc += [f"requires {show(r)}" for r in fn.requires]
            doc += [f"ensures {show(e)}" for e in fn.ensures]
            if fn.effects:
                doc.append(f"effects [{', '.join(fn.effects)}]")
            if doc:
                body = "\n    ".join(doc)
                self.emit(_docstring(body))
            self.emit(f"_vtok = {cname}.enter(({plist}{',' if len(params) == 1 else ''}))")
            if params:
                self.emit(f"{plist}{',' if len(params) == 1 else ''} = _vtok[0]")
            self.emit("try:")
            with self.block():
                for p in fn.params:
                    if p.type.name == "List":
                        self.emit(f"{py_name(p.name)} = tuple({py_name(p.name)})")
                self.exit_via = cname
                try:
                    if fn.extern_target:
                        self.emit(self.ret(f"_rt.extern({fn.extern_target!r})({plist})"))
                    elif fn.body is not None:
                        self.block_into(fn.body, RETURN)
                finally:
                    self.exit_via = None
            self.emit("finally:")
            self.emit(f"    {cname}.leave(_vtok)")
        self.emit("")
        self.emit("")
        self.fn = fn
        for i, ex in enumerate(fn.examples, 1):
            self.contract_fn(f"_example_{fn.name}_{i}", [], ex)

    def contract_fn(self, name: str, params: list[str], e: A.Expr) -> None:
        self.emit(f"def {name}({', '.join(params)}):")
        with self.block():
            self.value_into(e, RETURN)

    # ------------------------------------------------------------ statements
    def block_into(self, b: A.Block, dest: Optional[str]) -> None:
        for i, s in enumerate(b.stmts):
            last = i == len(b.stmts) - 1
            if last and isinstance(s, A.ExprStmt):
                self.value_into(s.expr, dest)
                return
            self.stmt(s)
        if dest == RETURN:
            if not (b.stmts and isinstance(b.stmts[-1], A.Return)):
                self.emit(self.ret("None"))
        elif dest is not None:
            self.emit(f"{dest} = None")

    def value_into(self, e: A.Expr, dest: Optional[str]) -> None:
        if isinstance(e, A.IfExpr) and not self.simple(e):
            cond = self.expr(e.cond)
            self.emit(f"if {cond}:")
            with self.block():
                self.block_into(e.then, dest)
            if e.else_ is not None:
                self.emit("else:")
                with self.block():
                    if isinstance(e.else_, A.IfExpr):
                        self.value_into(e.else_, dest)
                    else:
                        self.block_into(e.else_, dest)
            elif dest == RETURN:
                self.emit(self.ret("None"))
            elif dest is not None:
                self.emit("else:")
                self.emit(f"    {dest} = None")
            return
        if isinstance(e, A.MatchExpr):
            self.match_into(e, dest)
            return
        if isinstance(e, A.BlockExpr):
            self.block_into(e.block, dest)
            return
        code = self.expr(e)
        if dest == RETURN:
            self.emit(self.ret(code))
        elif dest is None:
            self.emit(code)
        else:
            self.emit(f"{dest} = {code}")

    def stmt(self, s: A.Stmt) -> None:
        if isinstance(s, A.Let):
            self.emit(f"{py_name(s.name)} = {self.expr(s.value)}")
        elif isinstance(s, A.Assign):
            n = py_name(s.name)
            self.emit(f"{n} {s.op} {self.expr(s.value)}")
            if id(s) in self.r.coercions:
                t = self.r.coercions[id(s)]
                self.emit(f'{n} = _rt.refine({n}, {self.checker_for(t)}, {self.ob(s, "refine")!r}, "{t}")')
        elif isinstance(s, A.Return):
            if s.value is None:
                self.emit(self.ret("None"))
            else:
                self.value_into(s.value, RETURN)
        elif isinstance(s, A.Assert):
            self.guarded_check(s.expr, self.ob(s, "assert"), "assert " + show(s.expr), "assert")
        elif isinstance(s, A.While):
            self.while_(s)
        elif isinstance(s, A.For):
            self.for_(s)
        elif isinstance(s, A.ExprStmt):
            self.value_into(s.expr, None)
        elif isinstance(s, A.Break):
            self.emit("break")
        elif isinstance(s, A.Continue):
            if self.loop_epilogues and self.loop_epilogues[-1] is not None:
                self.loop_epilogues[-1]()
            self.emit("continue")

    def guarded_check(self, cond: A.Expr, ob: str, text: str, kind: str) -> None:
        """A run-time check that costs nothing with VOW_CHECKS=0: the condition is only evaluated
        under `if _rt.CHECKS:` (an invariant such as `acc == sum(slice(xs, 0, i))` is O(n))."""
        pre, c = self.capture(lambda: self.expr(cond))
        self.emit("if _rt.CHECKS:")
        self.ind += 1
        for line in pre:
            self.emit(line)
        self.emit(f"_rt.check({c}, {ob!r}, {text!r}, {kind!r})")
        self.ind -= 1

    def invariant_checks(self, invs: list[A.Expr]) -> None:
        for inv in invs:
            self.guarded_check(inv, self.ob(inv, "loop-inv"), "loop invariant " + show(inv), "loop-inv")

    def capture(self, f):
        saved, saved_ind = self.out, self.ind
        self.out, self.ind = [], 0
        try:
            result = f()
            return self.out, result
        finally:
            self.out, self.ind = saved, saved_ind

    def while_(self, s: A.While) -> None:
        self.invariant_checks(s.invariants)
        pre, cond = self.capture(lambda: self.expr(s.cond))
        if pre:
            self.emit("while True:")
            self.ind += 1
            for line in pre:
                self.emit(line)
            self.emit(f"if not ({cond}):")
            self.emit("    break")
        else:
            self.emit(f"while {cond}:")
            self.ind += 1
        m = None
        if s.decreases is not None:
            m = self.fresh("measure")
            ob = self.ob(s, "decreases")
            self.emit(f"{m} = _rt.measure_nonneg({self.expr(s.decreases)}, {ob!r})")
        start = len(self.out)

        def epilogue(m=m):
            self.invariant_checks(s.invariants)
            if m is not None:
                self.emit(f"_rt.measure_decreased({m}, {self.expr(s.decreases)}, {self.ob(s, 'decreases')!r})")
        self.loop_epilogues.append(epilogue)
        try:
            self.block_into(s.body, None)
        finally:
            self.loop_epilogues.pop()
        epilogue()
        if len(self.out) == start:
            self.emit("pass")
        self.ind -= 1

    def for_(self, s: A.For) -> None:
        it = self.expr(s.iterable)
        self.emit(f"for {py_name(s.var)} in {it}:")
        with self.block():
            self.invariant_checks(s.invariants)
            self.loop_epilogues.append(None)
            try:
                self.block_into(s.body, None)
            finally:
                self.loop_epilogues.pop()

    def match_into(self, m: A.MatchExpr, dest: Optional[str]) -> None:
        scrut = self.fresh("m")
        self.emit(f"{scrut} = {self.expr(m.scrutinee)}")
        for i, arm in enumerate(m.arms):
            cond, binds = self.pattern(arm.pattern, scrut)
            self.emit(f"{'if' if i == 0 else 'elif'} {cond}:")
            with self.block():
                for name, val in binds:
                    self.emit(f"{py_name(name)} = {val}")
                self.value_into(arm.body, dest)
        self.emit("else:")
        self.emit(f"    _rt.unreachable({('match at ' + str(m.span))!r})")

    def pattern(self, p: A.Pattern, v: str) -> tuple[str, list[tuple[str, str]]]:
        if p.kind == "wild":
            return "True", []
        if p.kind == "bind":
            return "True", [(p.name, v)]
        if p.kind == "lit":
            return f"{v} == {self.expr(p.lit)}", []  # type: ignore[arg-type]
        conds: list[str] = []
        binds: list[tuple[str, str]] = []
        if p.name == "None":
            return f"{v} is NONE", []
        if p.name in ("Some", "Ok", "Err"):
            conds.append(f"isinstance({v}, {p.name})")
            subs = [f"{v}.{'error' if p.name == 'Err' else 'value'}"]
        else:
            enum, vname = p.name.split(".", 1)
            conds.append(f"isinstance({v}, {enum}_{vname})")
            variant = next(x for x in self.r.enums[enum].variants if x.name == vname)
            subs = [f"{v}.{py_name(f.name)}" for f in variant.fields]
        for sp, sv in zip(p.args, subs):
            c, b = self.pattern(sp, sv)
            if c != "True":
                conds.append(c)
            binds += b
        return " and ".join(conds), binds

    # ------------------------------------------------------------ expressions
    def simple(self, e: object) -> bool:
        """True if e compiles to a single Python expression (no statements needed)."""
        if isinstance(e, (A.MatchExpr, A.BlockExpr, A.Try, A.Hole, A.Lambda)):
            return False
        if isinstance(e, A.IfExpr):
            ok = all(len(b.stmts) == 1 and isinstance(b.stmts[0], A.ExprStmt) and self.simple(b.stmts[0].expr)
                     for b in [e.then] + ([e.else_] if isinstance(e.else_, A.Block) else []))
            if isinstance(e.else_, A.IfExpr):
                ok = ok and self.simple(e.else_)
            return ok and e.else_ is not None and self.simple(e.cond)
        if isinstance(e, A.Quant):
            return self.simple(e.domain) and self.simple(e.body)
        if isinstance(e, list):
            return all(self.simple(x) for x in e)
        if hasattr(e, "__dataclass_fields__"):
            return all(self.simple(getattr(e, f)) for f in e.__dataclass_fields__ if f != "span")
        if isinstance(e, tuple):
            return all(self.simple(x) for x in e)
        return True

    def expr(self, e: A.Expr) -> str:
        code = self._expr(e)
        if id(e) in self.r.coercions and not (isinstance(e, A.Call) and self.r.calls.get(id(e)) == "refine"):
            t = self.r.coercions[id(e)]
            c = self.checker_for(t)
            if c:
                code = f'_rt.refine({code}, {c}, {self.ob(e, "refine")!r}, "{t}")'
        return code

    def _expr(self, e: A.Expr) -> str:
        if isinstance(e, A.IntLit):
            return str(e.value)
        if isinstance(e, A.FloatLit):
            return repr(e.value)
        if isinstance(e, A.StrLit):
            return repr(e.value)
        if isinstance(e, A.BoolLit):
            return "True" if e.value else "False"
        if isinstance(e, A.UnitLit):
            return "None"
        if isinstance(e, A.Name):
            if e.id == "None" and self.r.calls.get(id(e)) == "None":
                return "NONE"
            return py_name(e.id)
        if isinstance(e, A.Hole):
            return f"_rt.hole({str(e.span)!r})"
        if isinstance(e, A.Lambda):
            return self.lambda_(e)
        if isinstance(e, A.ListLit):
            items = [self.expr(i) for i in e.items]
            return "(" + ", ".join(items) + ("," if len(items) == 1 else "") + ")"
        if isinstance(e, A.Field):
            if isinstance(e.obj, A.Name) and e.obj.id in self.r.enums and id(e.obj) not in self.r.types:
                return f"{e.obj.id}.{e.name}"
            return f"{self.expr(e.obj)}.{py_name(e.name)}"
        if isinstance(e, A.Index):
            return f"_rt.index({self.expr(e.obj)}, {self.expr(e.index)}, {self.ob(e, 'index')!r})"
        if isinstance(e, A.Unary):
            return f"(not {self.expr(e.operand)})" if e.op == "!" else f"(-{self.expr(e.operand)})"
        if isinstance(e, A.Binary):
            return self.binary(e)
        if isinstance(e, A.Call):
            return self.call(e)
        if isinstance(e, A.StructLit):
            return f"{e.name}(" + ", ".join(f"{py_name(n)}={self.expr(v)}" for n, v in e.fields) + ")"
        if isinstance(e, A.Try):
            t = self.fresh("r")
            self.emit(f"{t} = {self.expr(e.expr)}")
            self.emit(f"if isinstance({t}, Err) or {t} is NONE:")
            self.emit(f"    {self.ret(t)}")
            return f"{t}.value"
        if isinstance(e, A.Quant):
            fn = "all" if e.kind == "forall" else "any"
            dom = self.expr(e.domain)
            if self.simple(e.body):
                return f"{fn}({self.expr(e.body)} for {py_name(e.var)} in {dom})"
            q = self.fresh("q")
            self.emit(f"def {q}({py_name(e.var)}):")
            saved, self.exit_via = self.exit_via, None
            with self.block():
                self.value_into(e.body, RETURN)
            self.exit_via = saved
            return f"{fn}({q}({py_name(e.var)}) for {py_name(e.var)} in {dom})"
        if isinstance(e, A.IfExpr) and self.simple(e):
            then = self.expr(e.then.stmts[0].expr)  # type: ignore[union-attr]
            other = self.expr(e.else_) if isinstance(e.else_, A.IfExpr) else \
                self.expr(e.else_.stmts[0].expr)  # type: ignore[union-attr]
            return f"({then} if {self.expr(e.cond)} else {other})"
        if isinstance(e, (A.IfExpr, A.MatchExpr, A.BlockExpr)):
            t = self.fresh("v")
            self.value_into(e, t)
            return t
        return f"_rt.hole('unsupported {type(e).__name__}')"

    def binary(self, e: A.Binary) -> str:
        op = e.op
        if op in ("&&", "||", "==>"):
            left = self.expr(e.left)
            t = self.fresh("b")
            mark = len(self.out)
            self.emit(f"{t} = {'not ' if op == '==>' else ''}{left}")
            self.emit(f"if {'' if op == '&&' else 'not '}{t}:")
            self.ind += 1
            inner_mark = len(self.out)
            right = self.expr(e.right)
            if len(self.out) == inner_mark:
                self.ind -= 1
                del self.out[mark:]
                if op == "&&":
                    return f"({left} and {right})"
                if op == "||":
                    return f"({left} or {right})"
                return f"((not {left}) or {right})"
            self.emit(f"{t} = {right}")
            self.ind -= 1
            return t
        left, right = self.expr(e.left), self.expr(e.right)
        lt = self.r.types.get(id(e.left))
        is_float = isinstance(lt, Ty) and lt.name == "Float"
        if op == "/":
            fn = "fdiv" if is_float else "div"
            return f"_rt.{fn}({left}, {right}, {self.ob(e, 'div')!r})"
        if op == "%":
            return f"_rt.mod({left}, {right}, {self.ob(e, 'div')!r})"
        if op == "++":
            return f"({left} + {right})"
        return f"({left} {op} {right})"

    def call(self, e: A.Call) -> str:
        kind = self.r.calls.get(id(e))
        args = [self.expr(a) for a in e.args]
        if kind == "variant":
            f = e.func
            assert isinstance(f, A.Field) and isinstance(f.obj, A.Name)
            return f"{f.obj.id}.{f.name}({', '.join(args)})"
        assert isinstance(e.func, A.Name)
        name = e.func.id
        if kind in ("Some", "Ok", "Err"):
            return f"{name}({args[0]})"
        if kind == "refine":
            return f'_rt.refine({args[0]}, _is_{name}, {self.ob(e, "refine")!r}, "{name}")'
        if kind in ("user", "value"):
            return f"{py_name(name)}({', '.join(args)})"
        attr = BUILTIN_ATTR.get(name, name)
        if name == "unreachable":
            return f"_rt.unreachable({self.ob(e, 'builtin')!r})"
        obs = [o for o in self.r.obl_by_node.get(id(e), []) if o.kind == "builtin"]
        if obs:
            args.append(f"_ob={obs[0].id!r}")
        return f"_rt.{attr}({', '.join(args)})"

    def lambda_(self, e: A.Lambda) -> str:
        """A closure becomes a factory taking its captured values, so each closure keeps the values it
        saw when it was made (Python closures would see later rebindings of a loop variable)."""
        name = self.fresh("fn")
        caps = [py_name(n) for n in self.r.captures.get(id(e), [])]
        self.emit(f"def _make{name}({', '.join(caps)}):")
        with self.block():
            self.emit(f"def {name}({', '.join(py_name(p.name) for p in e.params)}):")
            saved, self.exit_via = self.exit_via, None
            with self.block():
                self.block_into(e.body, RETURN)
            self.exit_via = saved
            self.emit(f"return {name}")
        return f"_make{name}({', '.join(caps)})"

    # ------------------------------------------------------------ metadata for vow test / audit
    def meta(self) -> None:
        self.emit("__vow_meta__ = {")
        for fn in self.r.program.fns():
            params = [(p.name, str(p.type)) for p in fn.params]
            examples = [f"(_example_{fn.name}_{i}, {show(ex)!r})" for i, ex in enumerate(fn.examples, 1)]
            self.emit(f"    {fn.name!r}: {{'fn': {py_name(fn.name)}, 'params': {params!r}, "
                      f"'ret': {str(fn.ret)!r}, 'effects': {fn.effects!r}, 'ensures': {len(fn.ensures)}, "
                      f"'requires': {len(fn.requires)}, 'examples': [{', '.join(examples)}]}},")
        self.emit("}")
        self.emit("__vow_types__ = {")
        for name, td in self.r.refinements.items():
            self.emit(f"    {name!r}: ('refine', {str(td.base)!r}, _is_{name}),")
        for name, sd in self.r.structs.items():
            fields = [(f.name, str(f.type)) for f in sd.fields]
            self.emit(f"    {name!r}: ('struct', {name}, {fields!r}),")
        for name, ed in self.r.enums.items():
            vs = ", ".join(f"({v.name!r}, {name}_{v.name}, {[(f.name, str(f.type)) for f in v.fields]!r})"
                           for v in ed.variants)
            self.emit(f"    {name!r}: ('enum', [{vs}]),")
        self.emit("}")


def generate(r: CheckResult, standalone_runtime: Optional[str] = None) -> str:
    return Gen(r, standalone_runtime).program()
