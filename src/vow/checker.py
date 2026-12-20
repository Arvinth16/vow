"""Vow static checker: names, types, effects, totality, exhaustiveness, and proof obligations.

The checker never stops at the first error: it reports everything it can, each with a fix.
It also records every *proof obligation* (index bounds, division by zero, refinements,
callee preconditions, ensures, loop invariants, termination) so that codegen can check them
at run time and the prover can try to discharge them statically.
"""
from __future__ import annotations

import difflib
from dataclasses import dataclass, field
from typing import Optional

from . import syntax as A
from . import exhaust
from .diagnostics import Diagnostic
from .pretty import expr as show
from .vtypes import (BOOL, EFFECTS, FLOAT, GENERIC_ARITY, INT, NAT, NEVER, PRIMS, STR, UNIT, Subst,
                    T, Ty, TVar, builtin_overloads, fresh)

CTOR_BUILTINS = {"Some", "None", "Ok", "Err"}
SHADOWABLE = {"map", "filter", "fold", "find"}   # builtins added in 0.2; older programs may define them


@dataclass
class Obligation:
    id: str
    fn: str
    kind: str
    span: A.Span
    text: str
    node: object = None
    target: Optional[T] = None      # for refinement coercions

    def to_dict(self) -> dict:
        return {"id": self.id, "fn": self.fn, "kind": self.kind, "line": self.span.line,
                "col": self.span.col, "text": self.text}


@dataclass
class Var:
    ty: T
    mutable: bool


@dataclass
class Ctx:
    fn: Optional[A.FnDecl]
    mode: str                         # body | contract | example | test | pred | const
    effects: set[str]
    owner: str                        # obligation prefix


@dataclass
class CheckResult:
    program: A.Program
    diags: list[Diagnostic]
    obligations: list[Obligation]
    types: dict[int, T]
    obl_by_node: dict[int, list[Obligation]]
    coercions: dict[int, T]
    calls: dict[int, str]             # id(Call) -> "user" | "builtin" | "refine" | "variant" | ctor name
    structs: dict[str, A.StructDecl]
    enums: dict[str, A.EnumDecl]
    refinements: dict[str, A.TypeDecl]
    fns: dict[str, A.FnDecl]
    consts: dict[str, A.ConstDecl]
    recursive: set[str]
    scc_of: dict = field(default_factory=dict)
    captures: dict = field(default_factory=dict)    # id(Lambda) -> names of the `let` bindings it reads

    @property
    def ok(self) -> bool:
        return not any(d.severity == "error" for d in self.diags)


class Checker:
    def __init__(self, prog: A.Program):
        self.prog = prog
        self.diags: list[Diagnostic] = []
        self.obligations: list[Obligation] = []
        self.obl_by_node: dict[int, list[Obligation]] = {}
        self.types: dict[int, T] = {}
        self.coercions: dict[int, T] = {}
        self.calls: dict[int, str] = {}
        self.sub = Subst()
        self.scopes: list[dict[str, Var]] = []
        self.structs: dict[str, A.StructDecl] = {}
        self.enums: dict[str, A.EnumDecl] = {}
        self.refinements: dict[str, A.TypeDecl] = {}
        self.fns: dict[str, A.FnDecl] = {}
        self.consts: dict[str, A.ConstDecl] = {}
        self.counters: dict[str, int] = {}
        self.calls_graph: dict[str, set[str]] = {}
        self.recursive: set[str] = set()
        self.scc_of: dict[str, frozenset] = {}
        self.ctx = Ctx(None, "const", set(), "global")
        self.pending_lets: list[tuple[A.Let, T]] = []
        self.loop_depth = 0
        self.tenv: dict[str, T] = {}          # type parameters in scope (rigid) or being instantiated
        self.lambda_floor = 0                 # scopes below this index are outside the innermost fn value
        self.lambda_stack: list[A.Lambda] = []
        self.captures: dict[int, list[str]] = {}

    # ------------------------------------------------------------ reporting
    def err(self, code: str, span: A.Span, msg: str, fix: str = "", **ctx) -> None:
        self.diags.append(Diagnostic.at(code, span, msg, fix, "error", **ctx))

    def warn(self, code: str, span: A.Span, msg: str, fix: str = "", **ctx) -> None:
        self.diags.append(Diagnostic.at(code, span, msg, fix, "warning", **ctx))

    def oblige(self, kind: str, node: object, span: A.Span, text: str,
               target: Optional[T] = None) -> Obligation:
        owner = self.ctx.owner
        n = self.counters.get(owner, 0) + 1
        self.counters[owner] = n
        ob = Obligation(f"{owner}#{n}", owner, kind, span, text, node, target)
        self.obligations.append(ob)
        self.obl_by_node.setdefault(id(node), []).append(ob)
        return ob

    def suggest(self, name: str, pool) -> str:
        close = difflib.get_close_matches(name, list(pool), n=1)
        return f"did you mean `{close[0]}`?" if close else ""

    # ------------------------------------------------------------ types
    def resolve_ref(self, t: A.TypeRef) -> T:
        if t.name in self.tenv and not t.args:
            return self.tenv[t.name]
        if t.name == "Fn":
            return Ty("Fn", tuple(self.resolve_ref(a) for a in t.args))
        if t.name in PRIMS or t.name == "Nat":
            if t.args:
                self.err("V003", t.span, f"`{t.name}` takes no type arguments")
            return Ty(t.name)
        if t.name in GENERIC_ARITY:
            n = GENERIC_ARITY[t.name]
            if len(t.args) != n:
                self.err("V003", t.span, f"`{t.name}` takes {n} type argument(s), got {len(t.args)}",
                         f"write {t.name}[{', '.join(['T', 'E', 'V'][:n])}]")
                return Ty(t.name, tuple(fresh() for _ in range(n)))
            return Ty(t.name, tuple(self.resolve_ref(a) for a in t.args))
        if t.name in self.structs or t.name in self.enums or t.name in self.refinements:
            return Ty(t.name)
        pool = list(PRIMS) + list(GENERIC_ARITY) + list(self.structs) + list(self.enums) + \
            list(self.refinements) + ["Nat"]
        self.err("V002", t.span, f"unknown type `{t.name}`", self.suggest(t.name, pool))
        return fresh()

    def base_of(self, t: T) -> T:
        t = self.sub.resolve(t)
        seen = 0
        while isinstance(t, Ty) and seen < 20:
            if t.name == "Nat":
                return INT
            if t.name in self.refinements:
                t = self.resolve_ref(self.refinements[t.name].base)
                seen += 1
                continue
            break
        return t

    def is_refinement(self, t: T) -> bool:
        t = self.sub.resolve(t)
        return isinstance(t, Ty) and (t.name == "Nat" or t.name in self.refinements)

    def has_refinement(self, t: T) -> bool:
        t = self.sub.resolve(t)
        if isinstance(t, TVar):
            return False
        if self.is_refinement(t):
            return True
        if t.name in self.structs:
            return False   # struct invariants are checked at construction
        return any(self.has_refinement(a) for a in t.args)

    def unify(self, a: T, b: T) -> bool:
        return self.sub.unify(a, b, self.base_of)

    def show_ty(self, t: T) -> str:
        return str(self.sub.resolve(t))

    def coerce(self, e: A.Expr, actual: T, target: T, what: str) -> None:
        """Check that a value of type `actual` may flow where `target` is expected."""
        if not self.unify(actual, target):
            self.err("V003", e.span, f"{what}: expected `{self.show_ty(target)}`, found "
                     f"`{self.show_ty(actual)}`", self.conversion_hint(actual, target))
            return
        ra, rt = self.sub.resolve(actual), self.sub.resolve(target)
        if self.has_refinement(rt) and str(ra) != str(rt) and not (isinstance(ra, Ty) and ra.name == "Never"):
            self.coercions[id(e)] = rt
            self.oblige("refine", e, e.span, f"`{show(e)}` satisfies the refinement of `{rt}`", rt)

    def conversion_hint(self, actual: T, target: T) -> str:
        a, t = self.base_of(actual), self.base_of(target)
        if isinstance(a, Ty) and isinstance(t, Ty):
            if a.name == "Int" and t.name == "Float":
                return "convert explicitly with `to_float(x)`"
            if t.name == "Str":
                return "convert explicitly with `to_str(x)`"
            if a.name == "Option" and t.name != "Option":
                return "unwrap the Option with `match` or `unwrap_or(x, default)`"
            if a.name == "Result" and t.name != "Result":
                return "unwrap the Result with `match` or `?`"
            if t.name == "Option" and a.name != "Option":
                return "wrap the value: `Some(x)`"
        return ""

    # ------------------------------------------------------------ scopes
    def push(self) -> None:
        self.scopes.append({})

    def pop(self) -> None:
        self.scopes.pop()

    def bind(self, name: str, ty: T, mutable: bool, span: A.Span) -> None:
        if name == "_":
            return
        for s in self.scopes:
            if name in s:
                self.err("V011", span, f"`{name}` is already defined in this scope",
                         "pick a new name; Vow does not allow shadowing")
                return
        self.scopes[-1][name] = Var(ty, mutable)

    def lookup(self, name: str) -> Optional[Var]:
        for s in reversed(self.scopes):
            if name in s:
                return s[name]
        return None

    def lookup_use(self, name: str, span: A.Span, assigning: bool = False) -> Optional[Var]:
        """lookup() for a use in code: records closure captures and rejects capturing a `var`."""
        from .infer_fn import note_capture
        for i in range(len(self.scopes) - 1, -1, -1):
            if name in self.scopes[i]:
                v = self.scopes[i][name]
                note_capture(self, name, i, v.mutable, span, assigning)
                return v
        return None

    def scope_summary(self) -> dict[str, str]:
        out: dict[str, str] = {}
        for s in self.scopes:
            for k, v in s.items():
                out[k] = self.show_ty(v.ty)
        return out

    # ------------------------------------------------------------ driver
    def run(self) -> CheckResult:
        for item in self.prog.items:
            name = getattr(item, "name", None)
            if isinstance(item, A.Use):
                self.err("V002", item.span, f"module `{'::'.join(item.path)}` was not loaded",
                         "compile the file with `vow check FILE.vow` so `use` can find modules next to it")
                continue
            if isinstance(item, A.TestDecl):
                continue
            tables = [self.structs, self.enums, self.refinements, self.fns, self.consts]
            if name and any(name in t for t in tables):
                self.err("V011", item.span, f"`{name}` is defined twice")
                continue
            if isinstance(item, A.StructDecl):
                self.structs[item.name] = item
            elif isinstance(item, A.EnumDecl):
                self.enums[item.name] = item
            elif isinstance(item, A.TypeDecl):
                self.refinements[item.name] = item
            elif isinstance(item, A.FnDecl):
                if item.name in SHADOWABLE:
                    self.warn("V011", item.span, f"`{item.name}` hides the builtin `{item.name}` in this program",
                              "rename it if you meant to use the builtin")
                elif builtin_overloads(item.name) is not None or item.name in CTOR_BUILTINS:
                    self.err("V011", item.span, f"`{item.name}` is a builtin and cannot be redefined")
                self.fns[item.name] = item
            elif isinstance(item, A.ConstDecl):
                self.consts[item.name] = item
        for item in self.prog.items:
            if isinstance(item, A.TypeDecl):
                self.check_typedecl(item)
            elif isinstance(item, A.StructDecl):
                self.check_struct(item)
            elif isinstance(item, A.EnumDecl):
                for v in item.variants:
                    for f in v.fields:
                        self.resolve_ref(f.type)
            elif isinstance(item, A.ConstDecl):
                self.ctx = Ctx(None, "const", set(), item.name)
                self.push()
                ty = self.resolve_ref(item.type)
                self.coerce(item.value, self.infer(item.value, ty), ty, f"constant `{item.name}`")
                self.pop()
        self.scc_of = compute_sccs(self.fns)
        for item in self.prog.items:
            if isinstance(item, A.FnDecl):
                self.check_fn(item)
            elif isinstance(item, A.TestDecl):
                self.ctx = Ctx(None, "test", set(EFFECTS), f"test:{item.name}")
                self.push()
                self.infer_block(item.body, None)
                self.pop()
        self.check_mutual_recursion()
        for let, ty in self.pending_lets:
            if self.has_tvar(self.sub.resolve(ty)):
                self.err("V015", let.span, f"cannot infer the type of `{let.name}`",
                         f"annotate it: `let {let.name}: List[Int] = ...`")
        types = {k: self.sub.resolve(v) for k, v in self.types.items()}
        coercions = {k: self.sub.resolve(v) for k, v in self.coercions.items()}
        for ob in self.obligations:
            if ob.target is not None:
                ob.target = self.sub.resolve(ob.target)
        return CheckResult(self.prog, self.diags, self.obligations, types, self.obl_by_node,
                           coercions, self.calls, self.structs, self.enums, self.refinements,
                           self.fns, self.consts, self.recursive, self.scc_of, self.captures)

    def has_tvar(self, t: T) -> bool:
        if isinstance(t, TVar):
            return True
        return any(self.has_tvar(a) for a in t.args)

    def check_typedecl(self, td: A.TypeDecl) -> None:
        self.ctx = Ctx(None, "pred", set(), td.name)
        base = self.resolve_ref(td.base)
        self.push()
        self.bind("self", base, False, td.span)
        self.expect_bool(td.predicate, "refinement predicate")
        self.pop()

    def check_struct(self, sd: A.StructDecl) -> None:
        self.ctx = Ctx(None, "pred", set(), sd.name)
        seen = set()
        for f in sd.fields:
            if f.name in seen:
                self.err("V011", f.span, f"field `{f.name}` is declared twice")
            seen.add(f.name)
            self.resolve_ref(f.type)
        self.push()
        self.bind("self", Ty(sd.name), False, sd.span)
        for inv in sd.invariants:
            self.expect_bool(inv, "struct invariant")
        self.pop()

    def check_fn(self, fn: A.FnDecl) -> None:
        from .infer_fn import check_tparams
        self.tenv = check_tparams(self, fn)
        try:
            self._check_fn(fn)
        finally:
            self.tenv = {}

    def _check_fn(self, fn: A.FnDecl) -> None:
        for eff in fn.effects:
            if eff not in EFFECTS:
                self.err("V006", fn.span, f"unknown effect `{eff}`",
                         f"effects are: {', '.join(sorted(EFFECTS))}")
        self.calls_graph.setdefault(fn.name, set())
        self.push()
        params = [(p, self.resolve_ref(p.type)) for p in fn.params]
        for p, ty in params:
            self.bind(p.name, ty, False, p.span)
        ret = self.resolve_ref(fn.ret)
        self.ctx = Ctx(fn, "contract", set(), fn.name)
        for r in fn.requires:
            self.expect_bool(r, "requires clause")
        if fn.decreases is not None:
            self.coerce(fn.decreases, self.infer(fn.decreases, INT), INT, "decreases measure")
        if fn.extern_target is None and fn.body is not None:
            self.ctx = Ctx(fn, "body", set(fn.effects), fn.name)
            self.loop_depth = 0
            self.push()
            body_ty = self.infer_block(fn.body, ret)
            tail = fn.body.tail
            rt = self.sub.resolve(body_ty)
            if isinstance(rt, Ty) and rt.name == "Never":
                pass
            elif tail is not None:
                self.coerce(tail, body_ty, ret, f"value returned by `{fn.name}`")
            elif self.base_of(ret) != UNIT:
                self.err("V014", fn.span, f"`{fn.name}` must return `{self.show_ty(ret)}` but its body "
                         "ends without a value", "end the body with an expression or `return`")
            self.pop()
        self.ctx = Ctx(fn, "contract", set(), fn.name)
        self.push()
        self.bind("result", ret, False, fn.span)
        for e in fn.ensures:
            self.expect_bool(e, "ensures clause")
            self.oblige("ensures", e, e.span, f"ensures `{show(e)}`")
            if isinstance(e, A.BoolLit) and e.value:
                self.warn("V016", e.span, "`ensures true` promises nothing",
                          "state what `result` must satisfy")
            elif self.base_of(ret) != UNIT and not self.mentions(e, "result"):
                self.warn("V016", e.span, "this `ensures` does not mention `result`",
                          "relate `result` to the inputs")
        self.pop()
        if not fn.ensures and self.base_of(ret) != UNIT and fn.name != "main" and fn.extern_target is None:
            self.warn("V007", fn.span, f"`{fn.name}` returns a value but has no `ensures`",
                      "add `ensures <property of result>`; it becomes a proof goal and a test")
        self.ctx = Ctx(fn, "example", set(), f"{fn.name}.examples")
        for ex in fn.examples:
            self.expect_bool(ex, "example")
            if fn.effects:
                self.err("V013", ex.span, "examples can only be given for pure functions")
        self.pop()

    def check_mutual_recursion(self) -> None:
        reported = set()
        for name, scc in self.scc_of.items():
            if len(scc) < 2 or scc in reported:
                continue
            reported.add(scc)
            missing = sorted(n for n in scc if self.fns[n].decreases is None and not self.fns[n].partial)
            if missing:
                fn = self.fns[missing[0]]
                self.err("V009", fn.span, f"mutually recursive functions {sorted(scc)} need a `decreases` "
                         f"measure each (missing on {missing})",
                         "give every function in the cycle a `decreases` that shrinks across the calls "
                         "(e.g. remaining input length), or mark them `partial`")

    def mentions(self, e: object, name: str) -> bool:
        if isinstance(e, A.Name):
            return e.id == name
        if isinstance(e, list):
            return any(self.mentions(x, name) for x in e)
        if hasattr(e, "__dataclass_fields__"):
            return any(self.mentions(getattr(e, f), name) for f in e.__dataclass_fields__
                       if f != "span")
        if isinstance(e, tuple):
            return any(self.mentions(x, name) for x in e)
        return False

    def expect_bool(self, e: A.Expr, what: str) -> None:
        self.coerce(e, self.infer(e, BOOL), BOOL, what)

    # ------------------------------------------------------------ statements
    def infer_block(self, b: A.Block, expected: Optional[T]) -> T:
        self.push()
        diverges = False
        result: T = UNIT
        for i, s in enumerate(b.stmts):
            last = i == len(b.stmts) - 1
            t = self.check_stmt(s, expected if last else None)
            if isinstance(s, (A.Return, A.Break, A.Continue)) or (isinstance(self.sub.resolve(t), Ty)
                                           and self.sub.resolve(t).name == "Never"):
                diverges = True
            if last and isinstance(s, A.ExprStmt):
                result = t
        self.pop()
        return NEVER if diverges else result

    def check_stmt(self, s: A.Stmt, expected: Optional[T]) -> T:
        if isinstance(s, A.Let):
            ann = self.resolve_ref(s.type) if s.type else None
            vt = self.infer(s.value, ann)
            if ann is not None:
                self.coerce(s.value, vt, ann, f"value of `{s.name}`")
                vt = ann
            else:
                self.pending_lets.append((s, vt))
                if s.mutable and self.is_refinement(vt):
                    vt = self.base_of(vt)   # an unannotated `var` holds its base type
            self.bind(s.name, vt, s.mutable, s.span)
            return UNIT
        if isinstance(s, A.Assign):
            v = self.lookup_use(s.name, s.span, assigning=True)
            if v is None:
                self.err("V002", s.span, f"unknown variable `{s.name}`",
                         self.suggest(s.name, self.scope_summary()))
                self.infer(s.value, None)
                return UNIT
            if not v.mutable:
                self.err("V008", s.span, f"`{s.name}` is immutable", f"declare it with `var {s.name}`")
            vt = self.infer(s.value, v.ty)
            if s.op != "=":
                self.arith(s.op[0], s.value, v.ty, vt, s.span)
                if s.op[0] in "+-*" and self.has_refinement(v.ty):
                    self.coercions[id(s)] = self.sub.resolve(v.ty)
                    self.oblige("refine", s, s.span, f"`{s.name}` stays a valid `{self.show_ty(v.ty)}`",
                                self.sub.resolve(v.ty))
            else:
                self.coerce(s.value, vt, v.ty, f"assignment to `{s.name}`")
            return UNIT
        if isinstance(s, A.While):
            self.expect_bool(s.cond, "loop condition")
            self.contract_exprs(s.invariants, "loop invariant", s)
            if s.decreases is not None:
                self.with_mode("contract", lambda: self.coerce(
                    s.decreases, self.infer(s.decreases, INT), INT, "decreases measure"))
                self.oblige("decreases", s, s.span, f"loop measure `{show(s.decreases)}` decreases "
                            "and stays >= 0")
            elif not (self.ctx.fn and self.ctx.fn.partial) and self.ctx.mode != "test":
                self.err("V009", s.span, "this `while` loop has no `decreases` measure",
                         "add `decreases <non-negative Int that shrinks each iteration>`, e.g. "
                         "`decreases hi - lo`; or mark the function `partial`")
            self.loop_depth += 1
            self.infer_block(s.body, None)
            self.loop_depth -= 1
            return UNIT
        if isinstance(s, A.For):
            it = self.infer(s.iterable, None)
            elem = fresh("E")
            rit = self.sub.resolve(it)
            if isinstance(rit, Ty) and rit.name == "Str":
                elem = STR
            elif not self.unify(it, Ty("List", (elem,))):
                self.err("V003", s.iterable.span, f"`for` iterates over a List, found "
                         f"`{self.show_ty(it)}`", "use `for k in keys(m)` for maps")
            self.push()
            self.bind(s.var, elem, False, s.span)
            self.contract_exprs(s.invariants, "loop invariant", s)
            self.loop_depth += 1
            self.infer_block(s.body, None)
            self.loop_depth -= 1
            self.pop()
            return UNIT
        if isinstance(s, (A.Break, A.Continue)):
            word = "break" if isinstance(s, A.Break) else "continue"
            if self.loop_depth == 0 or self.ctx.mode not in ("body", "test"):
                self.err("V017", s.span, f"`{word}` is only allowed inside a `while` or `for` loop body")
            return NEVER
        if isinstance(s, A.Return):
            from .infer_fn import in_lambda_error
            if in_lambda_error(self, "return", s.span):
                return NEVER
            fn = self.ctx.fn
            if fn is None or self.ctx.mode != "body":
                self.err("V017", s.span, "`return` is only allowed in a function body")
                return NEVER
            ret = self.resolve_ref(fn.ret)
            if s.value is None:
                if self.base_of(ret) != UNIT:
                    self.err("V014", s.span, f"`return` needs a value of type `{self.show_ty(ret)}`")
            else:
                self.coerce(s.value, self.infer(s.value, ret), ret, "returned value")
            return NEVER
        if isinstance(s, A.Assert):
            self.with_mode("contract", lambda: self.expect_bool(s.expr, "assert"))
            self.oblige("assert", s, s.span, f"assert `{show(s.expr)}`")
            return UNIT
        if isinstance(s, A.ExprStmt):
            return self.infer(s.expr, expected)
        return UNIT

    def with_mode(self, mode: str, f):
        saved = self.ctx
        self.ctx = Ctx(saved.fn, mode, set() if mode == "contract" else saved.effects, saved.owner)
        try:
            return f()
        finally:
            self.ctx = saved

    def contract_exprs(self, exprs: list[A.Expr], what: str, node: object) -> None:
        for e in exprs:
            self.with_mode("contract", lambda e=e: self.expect_bool(e, what))
            self.oblige("loop-inv", e, e.span, f"loop invariant `{show(e)}` holds")

    # ------------------------------------------------------------ expressions
    def infer(self, e: A.Expr, expected: Optional[T]) -> T:
        from .infer_expr import infer_expr
        t = infer_expr(self, e, expected)
        self.types[id(e)] = t
        return t

    def arith(self, op: str, e: A.Expr, lt: T, rt: T, span: A.Span) -> T:
        lb, rb = self.base_of(lt), self.base_of(rt)
        if not self.unify(lb, rb):
            self.err("V003", span, f"`{op}` needs operands of the same type, found `{self.show_ty(lt)}` "
                     f"and `{self.show_ty(rt)}`", self.conversion_hint(rt, lt))
            return INT
        b = self.sub.resolve(lb)
        if isinstance(b, TVar):
            self.unify(b, INT)
            b = INT
        if b.name not in ("Int", "Float"):
            self.err("V003", span, f"`{op}` works on Int or Float, found `{b}`",
                     "use `++` to concatenate strings and lists" if op == "+" else "")
            return INT
        return b


def check(prog: A.Program) -> CheckResult:
    return Checker(prog).run()


def _callees(node: object, out: set[str]) -> set[str]:
    if isinstance(node, A.Name):        # calls, and functions passed as values
        out.add(node.id)
    if isinstance(node, list):
        for x in node:
            _callees(x, out)
    elif hasattr(node, "__dataclass_fields__"):
        for f in node.__dataclass_fields__:
            if f != "span":
                _callees(getattr(node, f), out)
    return out


def call_graph(fns: dict[str, A.FnDecl]) -> dict[str, set[str]]:
    return {n: {c for c in _callees(f.body, set()) if c in fns} for n, f in fns.items()}


def compute_sccs(fns: dict[str, A.FnDecl]) -> dict[str, frozenset]:
    """Tarjan's algorithm over the syntactic call graph. Maps each recursive function to its cycle."""
    graph = call_graph(fns)
    index: dict[str, int] = {}
    low: dict[str, int] = {}
    stack: list[str] = []
    on: set[str] = set()
    out: dict[str, frozenset] = {}
    counter = [0]

    def strong(v: str) -> None:
        index[v] = low[v] = counter[0]
        counter[0] += 1
        stack.append(v)
        on.add(v)
        for w in graph.get(v, ()):
            if w not in index:
                strong(w)
                low[v] = min(low[v], low[w])
            elif w in on:
                low[v] = min(low[v], index[w])
        if low[v] == index[v]:
            comp = []
            while True:
                w = stack.pop()
                on.discard(w)
                comp.append(w)
                if w == v:
                    break
            scc = frozenset(comp)
            if len(scc) > 1 or v in graph.get(v, ()):
                for w in scc:
                    out[w] = scc
    for v in graph:
        if v not in index:
            strong(v)
    return out
