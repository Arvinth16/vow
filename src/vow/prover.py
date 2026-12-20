"""The Vow prover: symbolic execution of each function into z3.

For every proof obligation the checker recorded, the prover asks z3 whether any input that meets
`requires` can break it, on every path that reaches it. Calls are modular (a callee is replaced by
its contract), loops by their invariants (modified variables are forgotten, then the invariant is
assumed), so the result is sound for the fragment it accepts: Int, Bool, Str, lists of those,
structs, enums, Option and Result. Anything else makes the function's obligations "unknown";
they are still checked at run time and by `vow test`.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Optional

import z3

from . import syntax as A
from .checker import CheckResult
from .symvals import SymList, SymStruct, SymSum, Types, Unsupported, Val, lower, make_solver, merge, sym_eq, to_python, uid
from .vtypes import T, Ty
from . import prover_builtins as PB

MAX_PATHS = 400


@dataclass(frozen=True)
class State:
    env: dict
    tys: dict
    pc: tuple


@dataclass
class ObResult:
    id: str
    kind: str
    line: int
    text: str
    status: str = "unreached"          # proved | refuted | unknown | unreached
    reason: str = ""
    cex: Optional[dict] = None
    paths: int = 0

    def to_dict(self) -> dict:
        return dict(self.__dict__)


@dataclass
class FnProof:
    fn: str
    obligations: list[ObResult] = field(default_factory=list)
    unsupported: str = ""
    seconds: float = 0.0


class Prover:
    def __init__(self, r: CheckResult, timeout_ms: int = 3000):
        self.r = r
        self.timeout_ms = timeout_ms
        self.types = Types(r)
        self.types.refine_hook = self.refine_facts
        self.results: dict[str, ObResult] = {}
        self.fn: Optional[A.FnDecl] = None
        self.params: dict[str, Val] = {}
        self.paths = 0
        self.depth = 0
        self.loops: list[dict] = []      # per enclosing loop: {"breaks": [...], "continues": [...]}
        self.opaque_nodes: set[int] = set()
        self.quant_depth = 0             # > 0 while evaluating a forall/exists body

    # ------------------------------------------------------------ solver
    def solver(self, pc) -> z3.Solver:
        s = make_solver(self.timeout_ms)
        s.add(*pc)
        return s

    def feasible(self, pc) -> bool:
        return self.solver(pc).check() != z3.unsat

    def obligation(self, node: object, kind: str, index: int = 0) -> Optional[ObResult]:
        obs = [o for o in self.r.obl_by_node.get(id(node), []) if o.kind == kind]
        if index >= len(obs):
            return None
        o = obs[index]
        if o.id not in self.results:
            self.results[o.id] = ObResult(o.id, o.kind, o.span.line, o.text)
        return self.results[o.id]

    def check(self, st: State, cond: z3.BoolRef, ob: Optional[ObResult]) -> None:
        if ob is None:
            return
        ob.paths += 1
        s = self.solver(st.pc)
        s.add(z3.Not(cond))
        res = s.check()
        if res == z3.unsat:
            if ob.status == "unreached":
                ob.status = "proved"
        elif res == z3.sat:
            if ob.status != "refuted":
                ob.status = "refuted"
                ob.reason = ""
                m = s.model()
                ob.cex = {k: to_python(m, v) for k, v in self.params.items()}
        else:
            if ob.status in ("unreached", "proved"):
                ob.status = "unknown"
                ob.reason = "solver timed out or gave up"

    # ------------------------------------------------------------ refinements
    def refine_pred(self, t: T, v: Val) -> z3.BoolRef:
        t = t if isinstance(t, Ty) else Ty("?")
        if t.name == "Nat":
            return v >= 0  # type: ignore[operator]
        if t.name in self.r.refinements:
            td = self.r.refinements[t.name]
            base = self.types.ref(td.base)
            st = State({"self": v}, {"self": base}, ())
            inner = self.refine_pred(base, v)
            return z3.And(inner, self.eval_bool(st, td.predicate, check=False))
        if t.name == "List" and isinstance(v, SymList):
            j = z3.Int(uid("j"))
            body = self.refine_pred(t.args[0], v.arr[j])
            if z3.is_true(z3.simplify(body)):
                return z3.BoolVal(True)
            return z3.ForAll([j], z3.Implies(v.in_bounds(j), body))
        if t.name == "Option" and isinstance(v, SymSum):
            return z3.Implies(v.is_("Some"), self.refine_pred(t.args[0], v.payloads["Some"][0]))
        return z3.BoolVal(True)

    def refine_facts(self, t: T, v: Val) -> list[z3.BoolRef]:
        facts = [self.refine_pred(t, v)]
        b = self.types.base(t)
        if isinstance(v, SymStruct) and b.name in self.r.structs:
            sd = self.r.structs[b.name]
            st = State({"self": v}, {"self": b}, ())
            for inv in sd.invariants:
                facts.append(self.eval_bool(st, inv, check=False))
        return facts

    # ------------------------------------------------------------ driver
    def prove_fn(self, fn: A.FnDecl) -> FnProof:
        t0 = time.time()
        self.fn, self.paths = fn, 0
        before = set(self.results)
        proof = FnProof(fn.name)
        for o in self.r.obligations:
            if o.fn == fn.name and o.id not in self.results:
                self.results[o.id] = ObResult(o.id, o.kind, o.span.line, o.text)
        self.types.tparams, self.types.tsubst = set(fn.tparams), {}
        try:
            if fn.body is None:
                raise Unsupported("extern function (trusted)")
            env, tys, pc = {}, {}, []
            for p in fn.params:
                t = self.types.ref(p.type)
                v, facts = self.types.fresh(t, p.name)
                env[p.name], tys[p.name] = v, t
                pc += facts
            self.params = dict(env)
            st = State(env, tys, tuple(pc))
            for r in fn.requires:   # each clause must be well defined (indices, divisors) given the earlier ones
                st = State(st.env, st.tys, st.pc + (self.eval_bool(st, r, check=True),))
            if not self.feasible(st.pc):
                proof.unsupported = "requires is unsatisfiable: every obligation holds vacuously"
            for s2, v in self.exec_block(st, fn.body):
                self.do_return(s2, v)
        except Unsupported as e:
            proof.unsupported = str(e)
            for o in self.r.obligations:
                res = self.results.get(o.id)
                if o.fn == fn.name and res and res.status != "refuted":
                    res.status, res.reason = "unknown", f"outside the provable fragment: {e}"
        except (z3.Z3Exception, AttributeError, TypeError, KeyError, AssertionError) as e:
            proof.unsupported = f"prover limitation: {type(e).__name__}: {e}"
            for o in self.r.obligations:
                res = self.results.get(o.id)
                if o.fn == fn.name and res and res.status != "refuted":
                    res.status, res.reason = "unknown", "solver error"
        proof.obligations = [self.results[o.id] for o in self.r.obligations
                             if o.fn == fn.name and o.id in self.results]
        del before
        proof.seconds = round(time.time() - t0, 3)
        return proof

    def do_return(self, st: State, v: Val) -> None:
        fn = self.fn
        assert fn is not None
        for e in fn.ensures:
            env = dict(st.env)
            env["result"] = v
            tys = dict(st.tys)
            tys["result"] = self.types.ref(fn.ret)
            s2 = State(env, tys, st.pc)
            self.check(s2, self.eval_bool(s2, e, check=True), self.obligation(e, "ensures"))

    def count_path(self) -> None:
        self.paths += 1
        if self.paths > MAX_PATHS:
            raise Unsupported(f"more than {MAX_PATHS} paths")

    # ------------------------------------------------------------ statements
    def exec_block(self, st: State, b: A.Block) -> list[tuple[State, Val]]:
        states = [st]
        for i, s in enumerate(b.stmts):
            last = i == len(b.stmts) - 1
            if last and isinstance(s, A.ExprStmt):
                out = []
                for cur in states:
                    out += self.eval(cur, s.expr)
                return out
            nxt: list[State] = []
            for cur in states:
                nxt += self.exec(cur, s)
            states = nxt
        return [(cur, None) for cur in states]

    def assume(self, st: State, f: z3.BoolRef) -> State:
        return State(st.env, st.tys, st.pc + (f,))

    def bind(self, st: State, name: str, v: Val, t: T) -> State:
        env = dict(st.env); env[name] = v
        tys = dict(st.tys); tys[name] = t
        return State(env, tys, st.pc)

    def exec(self, st: State, s: A.Stmt) -> list[State]:
        if isinstance(s, A.Let):
            if s.type is not None:
                t = self.types.ref(s.type)
            else:
                t = self.r.types.get(id(s.value), Ty("Int"))
                if s.mutable:
                    t = self.types.base(t)
            return [self.bind(s2, s.name, v, t) for s2, v in self.eval(st, s.value)]
        if isinstance(s, A.Assign):
            out = []
            for s2, v in self.eval(st, s.value):
                if s.op != "=":
                    cur = s2.env[s.name]
                    v = {"+=": cur + v, "-=": cur - v, "*=": cur * v}[s.op]  # type: ignore[operator]
                    if id(s) in self.r.coercions:
                        self.check(s2, self.refine_pred(self.r.coercions[id(s)], v), self.obligation(s, "refine"))
                out.append(self.bind(s2, s.name, v, s2.tys.get(s.name, Ty("Int"))))
            return out
        if isinstance(s, A.Return):
            if s.value is None:
                self.do_return(st, None)
                return []
            for s2, v in self.eval(st, s.value):
                self.do_return(s2, v)
            return []
        if isinstance(s, A.Assert):
            out = []
            for s2, v in self.eval(st, s.expr):
                self.check(s2, v, self.obligation(s, "assert"))
                out.append(self.assume(s2, v))
            return out
        if isinstance(s, A.ExprStmt):
            return [s2 for s2, _ in self.eval(st, s.expr)]
        if isinstance(s, A.Break):
            if not self.loops:
                raise Unsupported("break outside a loop")
            self.loops[-1]["breaks"].append(st)
            return []
        if isinstance(s, A.Continue):
            if not self.loops:
                raise Unsupported("continue outside a loop")
            self.loops[-1]["continues"].append(st)
            return []
        if isinstance(s, A.While):
            return self.exec_while(st, s)
        if isinstance(s, A.For):
            return self.exec_for(st, s)
        raise Unsupported(type(s).__name__)

    def assigned(self, node: object, out: set[str]) -> set[str]:
        if isinstance(node, A.Assign):
            out.add(node.name)
        if hasattr(node, "__dataclass_fields__"):
            for f in node.__dataclass_fields__:
                v = getattr(node, f)
                if isinstance(v, list):
                    for x in v:
                        self.assigned(x, out)
                elif hasattr(v, "__dataclass_fields__"):
                    self.assigned(v, out)
        return out

    def havoc(self, st: State, names: set[str]) -> State:
        env, tys, pc = dict(st.env), dict(st.tys), list(st.pc)
        for n in sorted(names):
            if n not in env:
                continue
            v, facts = self.types.fresh(tys[n], n)
            env[n] = v
            pc += facts
        return State(env, tys, tuple(pc))

    def check_invariants(self, st: State, invs: list[A.Expr]) -> None:
        for inv in invs:
            self.check(st, self.eval_bool(st, inv, check=True), self.obligation(inv, "loop-inv"))

    def assume_invariants(self, st: State, invs: list[A.Expr]) -> State:
        for inv in invs:
            st = self.assume(st, self.eval_bool(st, inv, check=False))
        return st

    def exec_while(self, st: State, s: A.While) -> list[State]:
        self.check_invariants(st, s.invariants)
        h = self.assume_invariants(self.havoc(st, self.assigned(s.body, set())), s.invariants)
        dec = self.obligation(s, "decreases")
        exits: list[State] = []
        for h2, c in self.eval(h, s.cond):
            inside = self.assume(h2, c)
            if self.feasible(inside.pc):
                m0 = None
                if s.decreases is not None:
                    m0 = self.eval_value(inside, s.decreases)
                    self.check(inside, m0 >= 0, dec)  # type: ignore[operator]
                frame = {"breaks": [], "continues": []}
                self.loops.append(frame)
                try:
                    ends = [a for a, _ in self.exec_block(inside, s.body)]
                finally:
                    self.loops.pop()
                for after in ends + frame["continues"]:
                    self.count_path()
                    self.check_invariants(after, s.invariants)
                    if m0 is not None:
                        m1 = self.eval_value(after, s.decreases)  # type: ignore[arg-type]
                        self.check(after, m1 < m0, dec)  # type: ignore[operator]
                exits += frame["breaks"]
            out = self.assume(h2, z3.Not(c))
            if self.feasible(out.pc):
                exits.append(out)
        return exits

    def exec_for(self, st: State, s: A.For) -> list[State]:
        dom = s.iterable
        out: list[State] = []
        if isinstance(dom, A.Call) and isinstance(dom.func, A.Name) and dom.func.id == "range":
            results = []
            for s1, lo in self.eval(st, dom.args[0]):
                for s2, hi in self.eval(s1, dom.args[1]):
                    results.append((s2, ("range", lo, hi)))
        else:
            results = [(s1, ("seq", v, None)) for s1, v in self.eval(st, dom)]
        for s1, (kind, a, b) in results:
            self.check_invariants(s1, s.invariants)
            h = self.assume_invariants(self.havoc(s1, self.assigned(s.body, set())), s.invariants)
            elem_t = self.r.types.get(id(dom))
            if isinstance(elem_t, Ty) and self.types.base(elem_t).name == "Str":
                et = Ty("Str")
            elif isinstance(elem_t, Ty) and elem_t.args:
                et = elem_t.args[0]
            else:
                raise Unsupported("for loop over a value of unknown type")
            x, facts = self.types.fresh(et, s.var)
            inside = self.bind(h, s.var, x, et)
            for f in facts:
                inside = self.assume(inside, f)
            if kind == "range":
                inside = self.assume(inside, z3.And(a <= x, x < b))
            elif isinstance(a, SymList):
                j = z3.Int(uid("k"))
                inside = self.assume(inside, z3.Exists([j], z3.And(a.in_bounds(j), a.arr[j] == lower(x))))
            frame = {"breaks": [], "continues": []}
            self.loops.append(frame)
            try:
                ends = [a for a, _ in self.exec_block(inside, s.body)]
            finally:
                self.loops.pop()
            for after in ends + frame["continues"]:
                self.count_path()
                self.check_invariants(after, s.invariants)
            out.append(h)
            out += frame["breaks"]
        return out

    # ------------------------------------------------------------ expressions
    def eval_value(self, st: State, e: A.Expr) -> Val:
        res = self.eval(st, e, check=False)
        if len(res) != 1:
            raise Unsupported("branching expression in a loop measure")
        return res[0][1]

    def combine(self, base: State, results: list[tuple[State, Val]]) -> z3.BoolRef:
        if not results:
            return z3.BoolVal(False)
        if len(results) == 1 and len(results[0][0].pc) == len(base.pc):
            return results[0][1]  # type: ignore[return-value]
        parts = []
        for s2, v in results:
            extra = s2.pc[len(base.pc):]
            parts.append(z3.And(*extra, v) if extra else v)
        return z3.Or(*parts)

    def eval_bool(self, st: State, e: A.Expr, check: bool) -> z3.BoolRef:
        return self.combine(st, self.eval(st, e, check))

    def eval(self, st: State, e: A.Expr, check: bool = True) -> list[tuple[State, Val]]:
        out = self._eval(st, e, check)
        if check and id(e) in self.r.coercions and not (isinstance(e, A.Call)
                                                        and self.r.calls.get(id(e)) == "refine"):
            t = self.r.coercions[id(e)]
            for s2, v in out:
                self.check(s2, self.refine_pred(t, v), self.obligation(e, "refine"))
        return out

    def eval_seq(self, st: State, es: list[A.Expr], check: bool) -> list[tuple[State, list[Val]]]:
        acc: list[tuple[State, list[Val]]] = [(st, [])]
        for e in es:
            nxt = []
            for s1, vals in acc:
                for s2, v in self.eval(s1, e, check):
                    nxt.append((s2, vals + [v]))
            acc = nxt
        return acc

    def _eval(self, st: State, e: A.Expr, check: bool) -> list[tuple[State, Val]]:
        from .prover_expr import eval_expr
        return eval_expr(self, st, e, check)


def prove(r: CheckResult, only: Optional[set[str]] = None, timeout_ms: int = 3000) -> list[FnProof]:
    p = Prover(r, timeout_ms)
    out = []
    for fn in r.program.fns():
        if only and fn.name not in only:
            continue
        out.append(p.prove_fn(fn))
    return out
